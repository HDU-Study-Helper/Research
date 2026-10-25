#!/usr/bin/env python3
"""
学习通只读探测 —— 验证 02-接口清单.md 里的接口在当前是否仍然可用。

严格约束：
  * 只调用 GET / 以及"查询语义的 POST"（课表、通知）
  * 不调用任何提交/上报/签到/进考场接口
  * 串行执行，每次请求间隔 DELAY 秒，不翻页、不并发
  * 原始响应落盘到 raw/ 便于比对，不在终端打印大量内容

用法：python3 probe_readonly.py
"""
import json
import os
import re
import sys
import time

import requests

BASE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(BASE, "raw")
OUT = os.path.join(BASE, "out")
COOKIE_JSON = os.path.join(BASE, "cookies.json")
DELAY = 1.5

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")

LOGIN_MARKERS = ("passport2.chaoxing.com/login", "用户登录")


def log(m):
    print(m, flush=True)


def save(name, text):
    os.makedirs(RAW, exist_ok=True)
    p = os.path.join(RAW, name)
    with open(p, "w", encoding="utf-8", errors="ignore") as f:
        f.write(text)
    return len(text)


def hidden(html, elem_id):
    m = re.search(r'id\s*=\s*["\']' + re.escape(elem_id) + r'["\'][^>]*value\s*=\s*["\']([^"\']*)["\']', html, re.I)
    if m:
        return m.group(1)
    m = re.search(r'value\s*=\s*["\']([^"\']*)["\'][^>]*id\s*=\s*["\']' + re.escape(elem_id) + r'["\']', html, re.I)
    return m.group(1) if m else None


class Probe:
    def __init__(self):
        self.s = requests.Session()
        self.s.headers.update({"User-Agent": UA, "Accept-Language": "zh-CN,zh;q=0.9"})
        self.results = []
        self._last = 0.0
        ck = json.load(open(COOKIE_JSON, encoding="utf-8"))["cookies"]
        for k, v in ck.items():
            self.s.cookies.set(k, v, domain=".chaoxing.com")

    def _throttle(self):
        dt = time.time() - self._last
        if dt < DELAY:
            time.sleep(DELAY - dt)
        self._last = time.time()

    def hit(self, label, method, url, *, params=None, data=None, save_as=None, ok=None):
        self._throttle()
        try:
            if method == "GET":
                r = self.s.get(url, params=params, timeout=30, allow_redirects=True)
            else:
                r = self.s.post(url, data=data, timeout=30, allow_redirects=True)
        except requests.RequestException as e:
            self.results.append({"label": label, "status": "NETERR", "detail": type(e).__name__})
            log(f"  ✗ {label}: 网络错误 {type(e).__name__}")
            return None

        redirected_to_login = any(m in r.url for m in LOGIN_MARKERS) or any(m in r.text[:4000] for m in LOGIN_MARKERS)
        body = r.text
        if save_as:
            save(save_as, body)

        # 状态判定：HTTP 200 + 未跳登录 + 可选的内容校验
        if r.status_code != 200:
            st = f"HTTP{r.status_code}"
        elif redirected_to_login:
            st = "LOGIN_REQUIRED"
        elif ok and not ok(body):
            st = "SHAPE_UNEXPECTED"
        else:
            st = "OK"

        self.results.append({
            "label": label, "status": st, "http": r.status_code,
            "bytes": len(body), "final_url": r.url[:160],
        })
        mark = {"OK": "✓", "LOGIN_REQUIRED": "⚠", "SHAPE_UNEXPECTED": "?"}.get(st, "✗")
        log(f"  {mark} {label}: {st} ({r.status_code}, {len(body)}B)")
        return body


def main():
    p = Probe()
    log("=== 1. 会话有效性 ===")
    base = p.hit("i.chaoxing.com/base", "GET", "https://i.chaoxing.com/base",
                 save_as="base.html", ok=lambda b: "账号" in b or "fid" in b)
    if base is None or p.results[-1]["status"] == "LOGIN_REQUIRED":
        log("会话无效，停止。请重新扫码登录。")
        json.dump(p.results, open(os.path.join(OUT, "results.json"), "w"), ensure_ascii=False, indent=1)
        return 1

    uid = re.search(r"var uid\s*=\s*'?(\d+)'?", base)
    fid = re.search(r'"fid"\s*:\s*"?(\d+)"?', base) or re.search(r"var fid\s*=\s*'(\d+)'", base)
    school = re.search(r'id="siteName"[^>]*title="([^"]+)"', base)
    name = re.search(r'账号：([^<\s"]{1,20})', base)
    profile = {
        "name": name.group(1) if name else None,
        "uid": uid.group(1) if uid else None,
        "fid": fid.group(1) if fid else None,
        "school": school.group(1) if school else None,
    }
    log(f"  账号={profile['name']} uid={profile['uid']} fid={profile['fid']} 学校={profile['school']}")

    log("\n=== 2. 课程列表 ===")
    cl = p.hit("courselistdata", "GET",
               "https://mooc2-ans.chaoxing.com/mooc2-ans/visit/courselistdata",
               params={"courseType": 1, "courseFid": profile["fid"] or "-1",
                       "courseTeacherid": 0, "courseOrderBy": 0},
               save_as="courselist.html", ok=lambda b: "stucoursemiddle" in b)
    courses = []
    if cl:
        seen = set()
        for href in re.findall(r'stucoursemiddle\?[^"\']+', cl):
            cid = re.search(r"courseid=(\d+)", href)
            kid = re.search(r"clazzid=(\d+)", href)
            cpi = re.search(r"cpi=(\d+)", href)
            if cid and kid:
                key = (cid.group(1), kid.group(1))
                if key in seen:
                    continue
                seen.add(key)
                courses.append({"courseid": key[0], "clazzid": key[1],
                                "cpi": cpi.group(1) if cpi else None})
        log(f"  解析到 {len(courses)} 门课（已去重）")

    log("\n=== 3. 全校考试安排 ===")
    p.hit("examcode/examlist", "GET",
          "https://mooc1-api.chaoxing.com/exam-ans/exam/test/examcode/examlist",
          save_as="exams_all.html", ok=lambda b: "dataTr" in b or "考试" in b)

    log("\n=== 4. 通知中心 ===")
    p.hit("getNoticeList", "POST", "https://notice.chaoxing.com/pc/notice/getNoticeList",
          data={"type": 0, "notice_type": 0, "lastValue": "", "sort": 0, "folderUUID": "",
                "kw": "", "startTime": "", "endTime": "", "gKw": "", "gName": "", "year": "",
                "tag": "", "fidsCode": "", "filterSenderPuids": "", "filterTags": ""},
          save_as="notices.json", ok=lambda b: '"notices"' in b or '"status"' in b)

    log("\n=== 5. 课表（当前周） ===")
    p.hit("getMyLessons", "POST", "https://kb.chaoxing.com/pc/curriculum/getMyLessons",
          data={}, save_as="schedule.json", ok=lambda b: "curriculum" in b or "lessons" in b)

    if courses:
        c = courses[0]
        log(f"\n=== 6. 单课程探测：courseid={c['courseid']} clazzid={c['clazzid']} ===")
        mid = p.hit("stucoursemiddle", "GET", "https://mooc1.chaoxing.com/visit/stucoursemiddle",
                    params={"courseid": c["courseid"], "clazzid": c["clazzid"],
                            "cpi": c["cpi"], "ismooc2": 1, "v": 2},
                    save_as="middle.html", ok=lambda b: "workEnc" in b or "courseid" in b)
        if mid:
            work_enc, enc, openc, exam_enc = (hidden(mid, "workEnc"), hidden(mid, "enc"),
                                              hidden(mid, "openc"), hidden(mid, "examEnc"))
            log(f"  签名: workEnc={bool(work_enc)} enc={bool(enc)} openc={bool(openc)} examEnc={bool(exam_enc)}")
            c.update({"workEnc": work_enc, "enc": enc, "openc": openc, "examEnc": exam_enc})

            log("\n  -- 章节与任务点 --")
            p.hit("studentcourse", "GET",
                  "https://mooc2-ans.chaoxing.com/mooc2-ans/mycourse/studentcourse",
                  params={"courseid": c["courseid"], "clazzid": c["clazzid"], "cpi": c["cpi"],
                          "enc": enc, "openc": openc, "fromMiddle": 1, "ut": "s",
                          "t": int(time.time() * 1000)},
                  save_as="chapters.html", ok=lambda b: "chapter_item" in b or "任务点" in b)

            log("\n  -- 作业列表 --")
            p.hit("work/list", "GET", "https://mooc1.chaoxing.com/mooc-ans/mooc2/work/list",
                  params={"courseId": c["courseid"], "classId": c["clazzid"], "cpi": c["cpi"],
                          "ut": "s", "enc": work_enc, "stuenc": enc, "openc": openc,
                          "t": int(time.time() * 1000), "isdisplaytable": 2, "pageNum": 1},
                  save_as="works.html", ok=lambda b: "work/task" in b or "作业" in b)

            log("\n  -- 考试列表 --")
            p.hit("exam-list", "GET", "https://mooc1.chaoxing.com/exam-ans/mooc2/exam/exam-list",
                  params={"courseId": c["courseid"], "classId": c["clazzid"], "enc": exam_enc},
                  save_as="exams_course.html")

            log("\n  -- 课程资料 --")
            p.hit("stu-datalist", "GET",
                  "https://mooc2-ans.chaoxing.com/mooc2-ans/coursedata/stu-datalist",
                  params={"courseid": c["courseid"], "clazzid": c["clazzid"],
                          "cpi": c["cpi"], "ut": "s"},
                  save_as="materials.html")

            log("\n  -- 讨论话题 --")
            p.hit("topicList", "GET", "https://groupweb.chaoxing.com/course/topic/topicList",
                  params={"courseId": c["courseid"], "clazzid": c["clazzid"],
                          "cpi": c["cpi"], "enc": enc},
                  save_as="topics.html")

    os.makedirs(OUT, exist_ok=True)
    json.dump({"profile": profile, "courses": courses, "results": p.results},
              open(os.path.join(OUT, "results.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    log("\n=== 汇总 ===")
    ok = sum(1 for r in p.results if r["status"] == "OK")
    log(f"  共 {len(p.results)} 个接口，OK={ok}，其他={len(p.results)-ok}")
    log(f"  原始响应: {RAW}/  汇总: {OUT}/results.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
