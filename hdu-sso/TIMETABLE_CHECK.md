# zfn_api 课表最小验证

## 结论

**杭电 SSO → 教务会话 → 课表 JSON 查询已跑通。** 最终验证时间为 2026-10-24 16:56:55 UTC 起。查询 2026–2027 学年第一学期，HTTP 200，`application/json;charset=UTF-8`，`kbList` 有 **17 条安排**，`sjkList` 有 **3 条实践记录**。17 条是原始安排数，不能直接当作 17 门去重课程。

所有课表项均存在 `kcmc`、`xqj`、`jc`、`zcd`、`cdmc`、`xm` 字段；这里只检查字段存在性，没有保存或展示实际个人课表。业务请求仅有一次课表 POST，没有查询成绩、考试、个人信息、通知或任何选退课操作。

## 接入与请求

参考仓库：[openschoolcn/zfn_api](https://github.com/openschoolcn/zfn_api)，本轮浅克隆提交 `7e6762e1409c891f18eba755e8f500d6aa1a9dd3`（2025-01-09）。固定源码：[get_schedule](https://github.com/openschoolcn/zfn_api/blob/7e6762e1409c891f18eba755e8f500d6aa1a9dd3/zfn_api.py#L535)。

```text
base_url = https://newjw.hdu.edu.cn/jwglxt/
POST https://newjw.hdu.edu.cn/jwglxt/kbcx/xskbcx_cxXsKb.html?gnmkdm=N2151
Content-Type: application/x-www-form-urlencoded
xnm=2026&xqm=3
```

base_url 需要保留 `/jwglxt/` 与末尾斜杠，否则仓库的 urljoin 可能定位错误。学期映射：第一学期 3、第二学期 12。此次按运行日期选择 2026 秋季学期，没有枚举其他学期。

未安装或执行仓库完整 SDK；审阅 `get_schedule` 后，通过已有 requests 会话复现它的端点、表单及响应结构。故可确认**端点访问兼容**，不能称为 SDK 全部解析逻辑验证成功。SDK 需接入 SSO 获得的教务 Cookie/同一 Session，不能调用其本地 RSA login 去重复尝试 SSO 密码。保留原 Cookie jar 的域和路径比扁平化 Cookie 字典更可靠。

SDK 默认 `RASPIANIE` 是硬编码作息，尚未核实是否符合杭电；`jc`、`zcd` 的所有格式以及 split/merge 处理也未做全面解析验收。不能从课表成功推断成绩、考试、通知等全部接口可用。

## 教务会话链与 HTTPS

实际链路为：

```text
SSO HTTPS GET /login?service=官方 HTTP service
SSO HTTPS POST /login?service=同一 service → 302，产生 ticket
教务 HTTPS GET /sso/driot4login?ticket=… → 302，产生 JSESSIONID / route
教务 HTTPS GET /sso/driot4login;jsessionid=… → 302
教务 HTTPS GET /jwglxt/ticketlogin?uid=…&timestamp=…&verify=… → 302
教务 HTTPS GET /jwglxt/xtgl/login_slogin.html → 302
教务 HTTPS GET /jwglxt/xtgl/index_initMenu.html?... → 200
教务 HTTPS POST /jwglxt/kbcx/xskbcx_cxXsKb.html?gnmkdm=N2151 → 200 JSON
```

保留 SSO 登录参数中官方注册的 HTTP service 原值，但收到已观察到的同域教务回调后，仅把传输协议升级为 HTTPS，路径和查询值保持不变。服务端接受了这条链路。未实际发出任何 HTTP 请求，TLS 证书校验未关闭。此结果不代表 CAS 已注册独立的 HTTPS service，也不代表浏览器具有 HSTS；只是证明本次 HTTPS 访问官方回调可成功完成会话转换。

`/jwglxt/ticketlogin` 是额外的教务票据桥接，其 uid/timestamp/verify 值也是敏感认证数据，不应保存到日志。不要自行伪造或推导这些参数，正常跟随服务器生成的跳转即可。

## 请求次数与安全记录

本课表阶段用户确认临时密码仍有效并授权重登。实际进行了三次认证尝试，三次 SSO 都返回了认证成功的 302，没有密码失败重试：

1. 第一次在 `;jsessionid` 的 HTTP 跳转处被客户端安全策略停止：2 GET + 1 认证 POST，未查课表。
2. 第二次在新观察到的 `/jwglxt/ticketlogin` HTTP 跳转处停止：3 GET + 1 认证 POST，未查课表。
3. 补齐已观察到的同域路径 HTTPS 升级后完成：7 GET + 1 认证 POST + 1 课表 POST。

这些重复源于验证脚本先前关闭会话以及按路径设置停止条件，增加了本可避免的登录次数；后续应保持一次内存 Session，在同一会话中处理已验证同域的正常 HTTPS 导航，避免因客户端脚本调整反复登录。没有继续请求其他学期或业务接口。

本研究累计 **27 次 GET、4 次认证 POST、1 次课表查询 POST**。此前报告中的较小数字属于历史阶段。

首次预检时，URL 路径中的 `;jsessionid` 未被原脱敏函数覆盖，曾出现在工具输出及本地 JSON。已修正 `safe_url` 并将本地记录清理为 `[REDACTED]`；已经产生的工具输出不能撤回。最新证据只保留 Cookie 名、参数名、字段名和数量；不保存课程内容、用户名、票据值或 Cookie 值。凭据通过执行工具的标准输入提交，不能保证不存在于工具会话记录中。

所有客户端 Cookie 已清理，但这不等于服务端注销。**请立即修改临时密码，并在账号管理页支持的情况下退出其他会话；不要把新密码发送到聊天。**

## 文件

- `check_timetable.py`：本轮单次课表读取工具，读取标准输入凭据，无重试；再次执行会重新登录，请勿无故重跑。
- `evidence/timetable-check.json`：最终成功链和脱敏课表统计。
- `evidence/timetable-preflight.json`：第一次客户端安全停止的记录，URL 会话值已脱敏。
- `inspect_flow.py`：已修复路径中的 jsessionid 脱敏。
- `repos/zfn_api/`：用户指定仓库的固定版本浅克隆，仅静态阅读。
