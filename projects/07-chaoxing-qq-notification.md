# songhahaha66/chaoxing_qq_notification

> 本卡片逐文件核对 `repos/chaoxing_qq_notification` 实际源码（Python 6 文件 867 行 + Vue 前端），所有接口均直接摘自代码，未做推测。

| 项 | 内容 |
|---|---|
| 仓库地址 | https://github.com/songhahaha66/chaoxing_qq_notification |
| Star | 10（2026-10 抓取） |
| 主语言 | Python（后端）+ Vue 3/TypeScript（前端） |
| License | 无 License 文件（默认保留全部权利，不可直接商用/分发） |
| 最近提交 | 2025-10-27（`7fe13bd feat: 添加考试监控脚本，定期检查并推送新考试通知`） |
| 项目类型 | 只读信息获取 + 通知推送（无写操作） |
| 与「信息获取」需求契合度 | ★★★☆☆ |
| 代码规模 | 51 文件；Python 867 行（`chaoxing_me.py` 144、`api.py` 247、`exam_monitor.py` 274、`main.py` 115、`postgres1.py` 58、`xxt_notify.py` 29）+ Vue/TS 前端 |

## 一句话定位

用「账号密码直接登录学习通 → 抓 HTML 页面 → 解析 li 标签」的方式拿到**作业列表 / 考试列表**，作业落 PostgreSQL、考试另存 JSON，再由 APScheduler 按剩余天数推 QQ（NapCat）；另带一个 FastAPI + Vue 的网页端做查询。

## 覆盖的信息域

| 业务域 | 支持 | 实现方式（接口/页面解析） | 备注 |
|---|---|---|---|
| 课程列表 | ❌ | 无课程目录请求 | 只能从作业列表条目里第二个 `<span>` 反推「科目名」（`chaoxing_me.py:60`），拿不到 courseId/clazzId |
| 章节与任务点 | ❌ | — | 未实现 |
| 作业列表/详情 | ✅ | 列表：`GET http://mooc1-api.chaoxing.com/work/stu-work` + BeautifulSoup 解析（`chaoxing_me.py:27-108`）；详情：先正则找 `/work/phone/doHomeWork?` 再拼 `mooc-ans` 前缀（`chaoxing_me.py:121-143`） | 该 URL 虽在 `mooc1-api` 域下，但**返回的是 HTML 页面，不是 JSON 接口**，靠 `li[data]`、`p`、`span.status`、`span.fr` 解析 |
| 考试安排 | ✅ | `GET https://mooc1-api.chaoxing.com/exam/phone/examcode` + BS4 解析 `li > dl > dt`、`span`、`li[data]`（`chaoxing_me.py:110-119`） | 同样是页面解析；只取考试名/状态/链接，**没有开始时间与截止时间** |
| 通知 | ❌ | — | 全仓库无任何公告/通知接口 |
| 课程资料 | ❌ | — | — |
| 课表 | ❌ | — | — |
| 云盘 | ❌ | — | — |
| 消息/IM | ❌（只出不进） | 出站：NapCat `POST {host}/send_private_msg`（`xxt_notify.py:10-26`） | 不读取学习通站内消息 |

## 关键接口（从代码提取，注明文件:行）

| 用途 | 方法 | URL / 路径 | 关键参数 | 出处 |
|---|---|---|---|---|
| 登录 | GET | `https://passport2-api.chaoxing.com/v11/loginregister` | `code=<明文密码>`、`cx_xxt_passport=json`、`uname=<账号>`、`loginType=1`、`roleSelect=true` | `chaoxing_me.py:15` |
| 登录成功判定 | — | 同上响应 JSON | `res.json()['mes'] == "验证通过"` | `chaoxing_me.py:17` |
| 作业列表（HTML） | GET | `http://mooc1-api.chaoxing.com/work/stu-work` | 无查询参数，仅靠 Cookie | `chaoxing_me.py:27` |
| 作业详情入口发现 | GET | 作业 `li[data]` 指向的 URL，页面内 `<script>` 中正则 `(/work/phone/doHomeWork\?[^']+)` | — | `chaoxing_me.py:121-132` |
| 作业详情（HTML） | GET | `https://mooc1-api.chaoxing.com/mooc-ans` + 上一步路径 | — | `chaoxing_me.py:130`、`134-143` |
| 考试列表（HTML） | GET | `https://mooc1-api.chaoxing.com/exam/phone/examcode` | 无参数 | `chaoxing_me.py:111` |
| 从 URL 提取作业主键 | — | 作业链接字符串 | `url.split('taskrefId=')[1].split('&')[0]` | `chaoxing_me.py:69-75` |
| QQ 推送 | POST | `{napcat.host}/send_private_msg` | `user_id`、`message[].type=text`、`Authorization: Bearer <token>` | `xxt_notify.py:11-26` |
| 自建查询 API | GET | `/get/homework`（分页）、`/get/homework/{taskrefId}` | `page`、`page_size`、Bearer JWT | `api.py:201-226` |
| 自建刷新 API | GET | `/update/homework` | 触发一次全量抓取入库 | `api.py:242-247` |
| 自建鉴权 | POST | `/token`、`/refresh-token` | OAuth2 password form / `refresh_token` | `api.py:171-199` |

## 登录与会话

- 登录方式（账号密码 / 短信 / 扫码 / cookie 导入）：**仅账号密码**，一次 GET 直接把明文密码放在 query 里（`chaoxing_me.py:15`）；无短信、无扫码、无 cookie 导入。
- 是否 AES 加密、密钥：**无加密**，`code=` 就是原始密码。与项目里其他实现（`ChaoxingHomeworks2Todo` 的 `u2oh6Vu^HWe4_AES` AES-CBC）相比明显是旧版/简化路径。
- 会话持久化方式：仅 `requests.Session` 内存 Cookie，进程退出即失效；`chaoxing_me.py:19-23` 把 cookie 拼进 headers。**没有落盘、没有复用**，每次启动都要重新登录。
- 关键文件：`chaoxing_me.py`（登录 + 全部抓取）、`xxt_notify.py`（推送）、`postgres1.py`（存储）、`main.py`（定时）、`api.py`（HTTP 层）、`exam_monitor.py`（考试轮询）。

## 架构与工程质量

- 目录结构：根目录 6 个平铺 Python 文件 + `frontend/`（Vite + Vue3 + Pinia + Element Plus）+ `Dockerfile`/`start.sh`；无分层。
- 依赖：`pyproject.toml:7-17` — apscheduler 3.11、beautifulsoup4、fastapi、psycopg2-binary、pyjwt、requests、uvicorn；`requires-python >= 3.14`（较激进）。前端 axios + element-plus。
- 测试：**无任何测试**，无 CI 之外的校验；`.github/workflows/deploy.yml` 只做部署。
- 文档质量：`readme.md` 给了建表 SQL、`config.ini` 样例、NapCat 配置，够跑起来；但明确写了「阿里云北京被学习通屏蔽，无法使用程序」（`readme.md:4`）。
- 明显缺陷（可验证）：
  - 截止时间是**推算**的：从「剩余166小时3分钟」正则反算 `now + 剩余`（`chaoxing_me.py:95-104`），随时间漂移，不是平台真值。
  - `main.py:47-50` 的 `get_all_homework()` 只 select 到 `schedule_task`，但 `main.py:57` 立刻访问 `homework['detail_url']` → 必然 `KeyError`，详情补全分支在 `main.py` 里跑不通（`api.py:127` 那版有 `detail_url`，两处实现不一致）。
  - `api.py:233-234` 用 `Account.account` / `Account.password`，而模型字段是 `chaoxing_account`/`chaoxing_password`（`api.py:16-18`）→ `AttributeError`。
  - `api.py:153`、`main.py:71-72` 在状态变更时把 `detail_url` 覆盖成列表页 `homework['url']`，会把已抓到的详情地址写坏。
  - `exam_monitor.py` 用**考试名**做去重键（`exam_monitor.py:137-142`），同名考试（如多门课都有「期中考试」）会被漏推。
  - `readme.md:52-53` 说 `[notify] remain_days` 可配，实际代码硬编码 `[2,1,0.5,0.3,0.1]` 天（`main.py:21`），配置项未被读取。
  - `exam_monitor.py:20` 的存储是 `exams_data.json`，**不是** PostgreSQL；PostgreSQL 只存作业（`postgres1.py:36` 固化 6 列）。

## 可复用性评估

**抓到的字段**
- 作业：`subject`（科目名，来自列表第二个 span）、`homework_name`、`homework_status`（「未提交」等文案）、`url`（作业详情页）、`taskrefId`、`remaining_time`（原文「剩余x小时y分钟」）、`deadline`（由剩余时间**推算**）。
- 详情：`question`（`h2.titType`）、`description`（`div.pad30` 内所有 `<p>` 拼接）（`chaoxing_me.py:138-143`）。
- 考试：`exam_name`、`exam_status`、`url` —— **没有时间字段**，也没有得分。
- 不抓：得分/批阅结果、课程 ID、班级 ID、章节、通知。

**能不能直接当「学习通信息获取接口层」用**
- 不能直接用，只能当「参考实现」。作为接口层它缺三样东西：①没有课程/班级标识，拿到的 `taskrefId` 无法与课程关联；②截止时间是算出来的，误差会累积，做提醒可以，做数据入库不可信；③状态是中文文案透传（「未提交」），没有归一化枚举。
- `mooc1-api.chaoxing.com/work/stu-work` 这个 URL 本身有价值（一份「全站作业汇总」的 HTML 页面，免去逐课程遍历），但它是移动端渲染页，字段全靠 CSS class 定位，页面一改版就崩。

**优点**
- 最短路径：登录 + 一次 GET 就能拿到全部课程作业，不需要 courseId/clazzId 两段式遍历，接入成本极低。
- 同时覆盖作业与考试两个信息域，且考试有独立的 30 秒轮询循环（`exam_monitor.py:211-241`），可直接借「新增考试」的 diff 逻辑。
- 有 PostgreSQL 表结构（`readme.md:12-24`）和 FastAPI/JWT 骨架，改造为服务相对省事。

**局限 / 坑**
- 明文密码进 URL：会进 Nginx/代理访问日志，安全上不可接受，必须换成 `passport2.chaoxing.com/fanyalogin` 或 AES 的 `v11/loginregister`。
- 无 License，法律上不可复制代码，只能读思路。
- 多处 `except: pass` / 裸 try（`chaoxing_me.py:74`、`main.py:65-66`），失败静默。
- `get_all_exam` 假定每个 `li` 都有 `dl`（`chaoxing_me.py:114-115`），页面出现一条异常项就整体崩，没有防御。
- 考试接口用的是 `exam/phone/examcode`（无 `exam-ans` 前缀），与 `keqi` 使用的 `exam-ans/exam/phone/examcode` 不同，说明超星存在多条并行路径，选哪条需要实测。
- 云服务器 IP 可能被风控（`readme.md:4`），部署环境受限。

## 结论

可作为「学习通作业/考试只读抓取的快速验证样板」：证明 `work/stu-work` 一个页面即可汇总作业、`exam/phone/examcode` 可汇总考试，两条都是 HTML 解析。但要作为通用信息获取接口层，必须重做三件事——换成带加密/正规会话的登录、补 courseId/clazzId 关联、把「剩余时间」换成真实截止时间（参考 `keqi` 或 `XuexitongJob` 的详情页方案）。字段层面它只覆盖 作业名/状态/链接/考试名/考试状态，**不含得分，不含通知**。
