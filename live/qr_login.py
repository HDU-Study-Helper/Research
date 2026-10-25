#!/usr/bin/env python3
"""
学习通（超星）二维码登录 —— 只做登录，不做任何业务操作。

协议（逆向自 passport2.chaoxing.com 登录页）：
  1. GET  /login?fid=-1&refer=...        页面隐藏域给出 uuid / enc
  2. GET  /createqr?uuid=<uuid>&fid=-1   返回二维码 PNG
  3. 轮询 POST /getauthstatus/v2          body: enc, uuid, doubleFactorLogin, forbidotherlogin
       data.type == 4 -> 已扫码，待手机确认
       data.type == 6 -> 手机端取消
       data.type == 7 -> 出错/过期，需换码
       data.status true -> 成功，cookie 已种下

安全约束：
  - 仅在本地保存 cookie，不外发
  - 轮询间隔 3 秒（与官方页面一致），不并发
"""
import json
import os
import re
import sys
import time

import requests

BASE = os.path.dirname(os.path.abspath(__file__))
QR_PNG = os.path.join(BASE, "qr.png")
COOKIE_JSON = os.path.join(BASE, "cookies.json")
STATUS_JSON = os.path.join(BASE, "qr_status.json")
QR_SESSION = os.path.join(BASE, "qr_session.json")

LOGIN_PAGE = "https://passport2.chaoxing.com/login?fid=-1&refer=https%3A%2F%2Fi.chaoxing.com"
CREATE_QR = "https://passport2.chaoxing.com/createqr?uuid={uuid}&fid=-1"
AUTH_STATUS = "https://passport2.chaoxing.com/getauthstatus/v2"

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")

POLL_INTERVAL = 3.0
MAX_POLLS = 100        # 3s * 100 = 300s


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def write_json(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def parse_inputs(html):
    """把页面里所有 <input> 解析成 {id: value}，不依赖属性顺序。"""
    out = {}
    for tag in re.findall(r"<input\b[^>]*>", html, re.I):
        m_id = re.search(r'\bid\s*=\s*["\']([^"\']+)["\']', tag, re.I)
        m_val = re.search(r'\bvalue\s*=\s*["\']([^"\']*)["\']', tag, re.I)
        if m_id:
            out[m_id.group(1)] = m_val.group(1) if m_val else ""
    return out


def new_qr(s):
    r = s.get(LOGIN_PAGE, timeout=30)
    if r.status_code != 200:
        raise RuntimeError(f"登录页返回 HTTP {r.status_code}")
    fields = parse_inputs(r.text)
    uuid, enc = fields.get("uuid"), fields.get("enc")
    if not uuid or not enc:
        raise RuntimeError("登录页未解析到 uuid/enc（页面结构可能已变）")
    dfl = fields.get("doubleFactorLogin") or "0"
    fol = fields.get("forbidotherlogin") or "0"

    qr = s.get(CREATE_QR.format(uuid=uuid), timeout=30,
               headers={"Referer": LOGIN_PAGE, "Accept": "image/*,*/*"})
    if qr.status_code != 200 or not qr.content.startswith(b"\x89PNG"):
        raise RuntimeError(f"二维码下载失败 HTTP {qr.status_code} {qr.content[:60]!r}")
    with open(QR_PNG, "wb") as f:
        f.write(qr.content)
    log(f"二维码已保存 {QR_PNG}（{len(qr.content)} 字节）")
    write_json(QR_SESSION, {"uuid": uuid, "enc": enc, "dfl": dfl, "fol": fol,
                            "cookies": s.cookies.get_dict(), "at": int(time.time())})
    return uuid, enc, dfl, fol


def poll_once(s, uuid, enc, dfl, fol):
    r = s.post(AUTH_STATUS, timeout=30,
               headers={"X-Requested-With": "XMLHttpRequest",
                        "Referer": LOGIN_PAGE,
                        "Accept": "application/json,*/*"},
               data={"enc": enc, "uuid": uuid,
                     "doubleFactorLogin": dfl, "forbidotherlogin": fol})
    try:
        return r.json()
    except ValueError:
        return {"status": False, "_raw": r.text[:200]}


def main():
    s = requests.Session()
    s.headers.update({"User-Agent": UA, "Accept-Language": "zh-CN,zh;q=0.9"})

    if "--resume" in sys.argv and os.path.exists(QR_SESSION):
        js = json.load(open(QR_SESSION, encoding="utf-8"))
        uuid, enc, dfl, fol = js["uuid"], js["enc"], js["dfl"], js["fol"]
        for k, v in (js.get("cookies") or {}).items():
            s.cookies.set(k, v, domain=".chaoxing.com")
        log(f"已还原 {len(js.get('cookies') or {})} 个会话 cookie")
        log("续用已有二维码会话（不重新生成）")
    else:
        uuid, enc, dfl, fol = new_qr(s)
    write_json(STATUS_JSON, {"state": "waiting_scan", "at": int(time.time())})
    log("请用「学习通」App 扫描 " + QR_PNG)

    last_type = None
    for i in range(MAX_POLLS):
        time.sleep(POLL_INTERVAL)
        try:
            resp = poll_once(s, uuid, enc, dfl, fol)
        except requests.RequestException as e:
            log(f"轮询网络错误（继续）: {type(e).__name__}")
            continue

        data = resp.get("data") if isinstance(resp.get("data"), dict) else {}
        typ = data.get("type")
        status = resp.get("status")

        if status is True or data.get("status") is True:
            cookies = s.cookies.get_dict()
            write_json(COOKIE_JSON, {
                "cookies": cookies,
                "uid": data.get("uid"),
                "nickname": data.get("nickname"),
                "at": int(time.time()),
            })
            write_json(STATUS_JSON, {"state": "ok", "nickname": data.get("nickname"),
                                     "uid": data.get("uid"), "at": int(time.time())})
            log(f"登录成功 nickname={data.get('nickname')} uid={data.get('uid')}")
            log(f"cookie 已保存 {COOKIE_JSON}（{len(cookies)} 项）")
            return 0

        if typ == 4 and last_type != 4:
            log(f"已扫码，等待手机端确认（nickname={data.get('nickname')}）")
            write_json(STATUS_JSON, {"state": "scanned", "nickname": data.get("nickname"),
                                     "at": int(time.time())})
        elif typ == 6:
            write_json(STATUS_JSON, {"state": "cancelled", "at": int(time.time())})
            log("手机端已取消登录")
            return 2
        elif typ == 7:
            write_json(STATUS_JSON, {"state": "expired", "at": int(time.time())})
            log("二维码失效或出错，请重新运行本脚本换码")
            return 3
        else:
            if last_type != typ:
                log(f"等待扫码…（type={typ}, status={status}）")
        last_type = typ

    write_json(STATUS_JSON, {"state": "timeout", "at": int(time.time())})
    log("等待超时（300s）")
    return 4


if __name__ == "__main__":
    sys.exit(main())
