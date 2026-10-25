# Jane-o-O-o-O/xuexitong-skill

| 项 | 内容 |
|---|---|
| 仓库地址 | https://github.com/Jane-o-O-o-O/xuexitong-skill |
| Star | 1（2026-10 抓取） |
| 主语言 | Python（>=3.10） |
| License | **无**（仓库无 LICENSE 文件，`pyproject.toml` 未声明 license 字段） |
| 最近提交 | 2026-10-16 |
| 项目类型 | 客户端 + Agent Skill（**含写操作**：上传附件 / 暂存 / 交卷；查询部分为只读） |
| 与「信息获取」需求契合度 | ★★★★☆（只取查询子集时） |
| 代码规模 | 34 文件 / 5279 行 Python（homework.py 839、student.py 501、session.py 365、courses.py 282、materials.py 248、local.py 266、cli.py 231；tests 1876 行） |

## 一句话定位

一个「Agent Skill 形态」的学习通本地 CLI：`SKILL.md` 教模型怎么按需查询，`scripts/` 提供 28 个子命令，覆盖课程/章节/作业/考试/通知/课表/资料/错题/学情，**唯一实现了扫码登录**，并内置了本批次最保守的访问节流（8 秒间隔、每命令 8 次请求、60 秒批次冷却、验证冷却 15 分钟）；同时它**不是纯只读项目**——`upload`/`save`/`submit` 会真的写远端。

## 覆盖的信息域

| 业务域 | 支持 | 实现方式（接口/页面解析） | 备注 |
|---|---|---|---|
| 课程列表 | ✅ | GET `mooc2-ans.../courselistdata?courseType=1&courseFid=<fid>`，按 `<div class="course` 切卡片解析（courses.py:13-37） | 注释记录了一个真坑：不能按 `</li>` 切，否则课名会被解析成「移动到」 |
| 章节与任务点 | ✅ | GET `mycourse/studentcourse`，两套格式兼容：全局 `已完成任务点: N/M`，或退化按节统计（courses.py:72-134） | 新旧页面标记都处理了（`icon_yiwanc` 旧 / `catalog_points_yi==0` 新） |
| 作业列表/详情 | ✅ | 列表 GET `mooc2/work/list`（homework.py:47-62）；全局未交 GET `mooc1-api.../work/stu-work`（186）；详情 `resolve` → `fetch` 按页读题（190-256, 429-486） | 状态映射用词表（`PENDING_WORDS`/`DONE_WORDS`，homework.py:33-45），未知归 unknown |
| 考试安排 | ✅ | 课程考试页 GET `mooc1.../exam-ans/mooc2/exam/exam-list`（courses.py:174-183）；`todos --deep` 汇总未完成考试 | 只读列表与状态，不能进考试 |
| 通知 | ✅ | POST `notice.chaoxing.com/pc/notice/getNoticeList`（student.py:13, 22-35），解析 `attachment` JSON 里的作业/考试跳转链接（37-67） | 支持 `--unread-only`、`--keyword` 客户端过滤 |
| 课程资料 | ✅ | GET `stu-datalist`（materials.py:60-71），递归展开 `--max-depth` 默认 4（73-89）；下载 `downloadData`（155-215） | 下载带 302 + `Referer: pan-yz.chaoxing.com`，失败不覆盖已有文件 |
| 课表 | ✅ | POST `kb.../getMyLessons`，`--week N` 或当前周（student.py:16, 69-72, 129-158） | 按周过滤用 `week_matches` 解析周次串 |
| 云盘 | ❌ | 无 | — |
| 消息/IM | ❌ | 无 | `SKILL.md` 明说「当前没有消息私聊、签到、刷课、视频进度上报或考试作答接口」 |

## 关键接口（从代码提取，注明文件:行）

| 用途 | 方法 | URL / 路径 | 关键参数 | 出处 |
|---|---|---|---|---|
| 扫码：取 uuid/enc | GET | `https://passport2.chaoxing.com/login?fid=-1&refer=https%3A%2F%2Fi.chaoxing.com` | 解析隐藏域 `uuid`、`enc`、`doubleFactorLogin`、`forbidotherlogin` | qr_login.py:32, 59-79 |
| 扫码：二维码图片 | GET | `https://passport2.chaoxing.com/createqr?uuid=<uuid>&fid=-1` | `Referer: <登录页>`、`Accept: image/*,*/*`；校验响应以 `\x89PNG` 开头 | qr_login.py:33, 69-79 |
| 扫码：轮询状态 | POST | `https://passport2.chaoxing.com/getauthstatus/v2` | form：`enc`、`uuid`、`doubleFactorLogin`、`forbidotherlogin`；`X-Requested-With: XMLHttpRequest`；`type=4` 已扫码待确认 / `6` 取消 / `7` 出错 / `status=true` 成功 | qr_login.py:34, 82-99, 156-190 |
| 密码登录（备用） | POST | `https://passport2.chaoxing.com/fanyalogin` | `fid=-1`、`uname`=AES(手机号)、`password`=AES(密码)、`refer=https%3A%2F%2Fi.chaoxing.com`、`t=true`、`forbidotherlogin=0`、`validate=""`、`doubleFactorLogin=0`、`independentId=0`、`independentNameId=0` | session.py:293-315 |
| 登录态检查 | GET | `https://i.chaoxing.com/base` | 判据 = 页面里出现自己的 `_uid`（避免「账号」字样假阳性） | session.py:228-234, 332-348 |
| 课程列表 | GET | `https://mooc2-ans.chaoxing.com/mooc2-ans/visit/courselistdata` | `courseType=1`、`courseFid=<fid>` | courses.py:15-19 |
| 课程中间页（取签名） | GET | `https://mooc1.chaoxing.com/visit/stucoursemiddle` | `courseid`、`clazzid`、`cpi`、`ismooc2=1`、`v=2` | courses.py:55-63 |
| 章节 | GET | `https://mooc2-ans.chaoxing.com/mooc2-ans/mycourse/studentcourse` | `courseid`、`clazzid`、`cpi`、`enc`、`openc`、`fromMiddle=1`、`ut=s` | courses.py:127-134 |
| 课程考试列表 | GET | `https://mooc1.chaoxing.com/exam-ans/mooc2/exam/exam-list` | `courseid`、`clazzid`、`cpi`、`ut=s`、`t=<ms>`、`stuenc=<页面 enc>`、`enc=<examEnc>`、`openc` | courses.py:174-183 |
| 课程讨论 | GET | `https://groupweb.chaoxing.com/course/topic/topicList` | `courseid`、`clazzid`、`cpi`、`ut=s`、`t`、`stuenc`、`bbsid`、`showAIEnc`、`supportAI`、`enc`（带 `Referer: https://groupweb.chaoxing.com/`） | courses.py:184-193, 263 |
| 作业列表（单课） | GET | `https://mooc1.chaoxing.com/mooc2/work/list` | `courseId`、`classId`、`cpi`、`ut=s`、`openc`、`enc=<workEnc>`、`t=<ms>`、`stuenc=<页面 enc>`、`isdisplaytable=2` | homework.py:47-62 |
| 全局未交作业 | GET | `https://mooc1-api.chaoxing.com/work/stu-work` | 无 | homework.py:186 |
| 作业详情/读题 | GET | 由 `resolve` 解析出的 `doHomeWorkUrl`（`mooc1-api.chaoxing.com` 下） | `--start-index` 分页，默认只读 1 页 | homework.py:190-256, 429-486 |
| 题干附件下载 | GET | `https://mooc1.chaoxing.com/mooc-ans/ueditorupload/read?<params>` | 由题目附件字段拼出 | homework.py:499 |
| 通知 | POST | `https://notice.chaoxing.com/pc/notice/getNoticeList` | `type=0`、`notice_type=0`、`lastValue=""`、`sort=0`、`pageSize=<N>` | student.py:13, 22-35 |
| 课表 | POST | `https://kb.chaoxing.com/pc/curriculum/getMyLessons` | `week=<N>` 或空 | student.py:16, 69-72 |
| 课程活动（签到/投票等列表） | GET | `https://mobilelearn.chaoxing.com/v2/apis/active/student/activelist` | `fid`、`courseId`、`classId`、`showNotStartedActive=1` | student.py:19, 74-81 |
| 错题集 | GET | `https://mooc2-ans.chaoxing.com/mooc2-ans/wrongque/page`（页面）+ `.../wrongque/data`（数据） | `key_word`、`topic_arr`、`qtype` | student.py:292-295, 338-356 |
| 学情统计 | GET | `https://stat2-ans.chaoxing.com/study-data/index` + `study-data/<ep>` | 逐 endpoint 抓表格（`STUDY_STATS` 列表，student.py:375-390） | student.py:298, 391-429 |
| 资料列表 | GET | `https://mooc2-ans.chaoxing.com/mooc2-ans/coursedata/stu-datalist` | `courseid`、`clazzid`、`pages`、`type=1`、`dataName`、`dataId`、`parent`、`order`、`enc`、`cpi`、`t`、`microTopicId` | materials.py:60-71 |
| 资料下载 | GET（302） | `https://mooc1.chaoxing.com/coursedata/downloadData` | 由 `dataId` 拼出；带 `Referer: https://pan-yz.chaoxing.com/` | materials.py:155, 173-215 |
| **写**：上传附件 | POST | `https://mooc1-api.chaoxing.com/upload-ans` | 文件二进制，取回 `objectId` | homework.py:579, 659-692 |
| **写**：暂存 / 交卷 | POST | `https://mooc1-api.chaoxing.com/mooc-ans/work/phone/doNormalHomeWorkSubmit?tempSave=true\|false` | `X-Requested-With: XMLHttpRequest`，`Referer` 默认 `work/stu-work` | homework.py:694-717, 773-830 |

CLI 共 28 个子命令（`cli.py:60-231` 注册）：`login`、`set-cookie`、`check`、`session-info`、`request-status`、`courses`、`works`、`wrongque`、`study`、`notices`、`schedule`、`todos`、`download`、`materials`、`chapters`、`exams`、`topics`、`course`、`pending`、`resolve`、`fetch`、`template`、`download-attachments`、`verify`、`save`、`upload`、`submit`、`qr-login`（`qr_login.py` 独立入口）。

## 登录与会话

- 登录方式（账号密码 / 短信 / 扫码 / cookie 导入）：**三种都有**——`qr-login` 扫码（本项目独有）、`login` 账号密码（密码可省略走 `getpass` 隐式输入）、`set-cookie` 从本机浏览器导入 cookie（session.py:318-329）。
- 是否 AES 加密、密钥：密码登录**是**：`AES_KEY = b"u2oh6Vu^HWe4_AES"`（session.py:27），AES-128-CBC + PKCS7 + base64，key=iv，`encode_account` 在 session.py:49-54。扫码路径**完全不涉及 AES**（由学习通页面自己的 JS 完成）。
- 会话持久化方式：`~/.xuexitong/session_cookies.json`（`XUEXITONG_HOME` 可改，`--session` 可指定），存 `{cookies:{name:value}, detail:[{name,value,domain,path,expires,secure}], savedAt}` 并保留 `expires`（session.py:161-186）；能从 `p_auth_token` 这个 JWT 里解出 `exp` 作为登录态权威过期时间（147-158）。cookie 统一种在父域 `.chaoxing.com`，避免 `CookieConflictError`（129-145）。
- 关键文件：`xuexitong/SKILL.md`（执行入口/行为约束）、`scripts/qr_login.py`、`scripts/chaoxing/{session,courses,homework,materials,student,local,cli}.py`、`references/{queries,homework}.md`。

## 架构与工程质量

- 目录结构：`xuexitong/` 为可安装技能（`SKILL.md` + `scripts/` + `references/` + `agents/openai.yaml`），`tests/` 独立；模块按域拆分（session/courses/homework/materials/student/overview/local/cli/markup/common），`local.py` 专门管限速与冷却，`markup.py` 提供轻量 HTML 遍历。
- 依赖：`requests` + `pycryptodome`（`scripts/requirements.txt`），无框架。
- 测试：**离线回归 1876 行**（`tests/run.py` 用 `unittest` 并 patch 掉 `HTTPAdapter.send`，任何真实网络请求都会 AssertionError），覆盖解析、会话存储、作业写入流程、查询范围、请求停止、本地互斥、CLI/QR；另有 `tests/live_smoke.py` 需显式运行且**禁止一切非 GET/HEAD**，不调用上传/暂存/提交。
- 文档质量：**很有特色**。`SKILL.md` 不是给人看的功能清单，而是给模型的**行为约束**（默认只查一个列表、拿到足够信息就停、不为确认空结果扩大范围、写操作需明确授权、交卷必须 `--confirm`）；`README.md` 有会话与访问策略表（8 秒间隔 / 8 请求预算 / 60 秒冷却 / 15 分钟验证冷却 / 429 ≥60 秒）与「为什么目录、题量或查询结果可能不完整」的诚实说明。缺点是缺 License、缺逐接口协议文档（没有 01 号那种逆向备忘）。

## 可复用性评估

**优点**

- **查询覆盖面仅次于 01 号项目**，且多出三样别处没有的：**扫码登录**、**错题集**、**学情统计**（`stat2-ans/study-data`，01 号项目在这个域是 403）、以及**课程活动列表**（`mobilelearn.../activelist`）。
- **访问节流是本批次最认真的**：`MIN_REQUEST_INTERVAL=8`、`QUERY_REQUEST_LIMIT=8`、`BATCH_COOLDOWN=60`（local.py:17-19），重定向也计入请求数，冷却状态跨进程持久化，`request-status` 能离线查看剩余冷却与脱敏原因。做长期运行的采集层时，这套策略比 01 号项目的「不主动加间隔」安全得多。
- 扫码登录流程完整可用：`uuid/enc` 提取 → `createqr` 取 PNG → 轮询 `getauthstatus/v2` 的四态处理（已扫码/取消/出错/成功）都有，且写 `qr_status.json` 供宿主轮询展示。
- 解析工程细节扎实：课程按卡片切分、章节两套格式兼容、作业状态词表、下载「失败不覆盖已有文件」+ 空/长度不符即报错（materials.py:173-215）、Windows 保留名文件名兜底（`_safe_filename`，158-172）。
- `SKILL.md` 的行为约束写法对「让 LLM 安全使用」很有参考价值（明确禁止默认全课扫描、禁止连续重跑扩大读取）。

**局限 / 坑**

- **含真实写操作**：`upload`、`save`（暂存）、`submit --confirm`（交卷）都会写远端（homework.py:579, 694-717, 773-830）。按本项目「只读获取信息」的定位，必须**只调用查询子集**（courses/chapters/works/pending/todos/notices/schedule/materials/download/exams/wrongque/study），并把写命令从封装层移除或禁用。
- **无 License**：仓库没有 LICENSE 文件，`pyproject.toml` 也没有 license 字段。默认版权保留，**不能合法地直接复制其代码进本项目**，只能参考协议与思路（这一点比 01/02/03/04 号项目都严格）。
- **无消息/IM、无云盘**；资料目录不自动翻页（README 明说），递归有深度上限；抓题默认 1 页、有页数上限。
- 8 秒强制间隔 + 每命令 8 次请求的预算，对「一次性拉全量」的场景非常慢（20 门课的作业看板要跑很久）；这是刻意的保守设计，不是缺陷，但选型时要算清楚。
- 页面解析同样是正则/HTML 遍历，改版即失效；`stat2-ans` 学情接口在 01 号项目里被 WAF 403，这里能用说明走了不同路径（`study-data/<ep>` 逐个抓表格），稳定性未经验证。
- 星数 1，单人维护，无 CI。

## 结论

**可以作为「只读信息获取」的参考实现与协议字典，但不宜整体复用（License 缺失 + 含写操作）。** 它的独特价值有三点：① 扫码登录是本批次唯一实现，可直接照着重写（`qr_login.py` 的 `createqr` + `getauthstatus/v2` 四态协议）；② 限速/冷却模型（8 秒、8 请求预算、跨进程冷却）值得整体移植到本项目的信息层；③ 错题集、学情统计、课程活动列表三个域别的项目都没有，接口 URL 与参数可从这里取。

缺的东西：① **License**（法律上不可直接抄代码，只能参考协议）；② 纯只读封装（需自己剥掉 upload/save/submit 三条路径）；③ 消息/IM、云盘；④ 资料翻页与批量下载；⑤ 逐接口协议文档（`SKILL.md` 写的是行为约束，不是参数手册）。定位上它更像「功能最全的个人客户端」，而不是「可嵌入的信息接口层」。
