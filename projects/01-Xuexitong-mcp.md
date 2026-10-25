# DanMo661/Xuexitong-mcp

| 项 | 内容 |
|---|---|
| 仓库地址 | https://github.com/DanMo661/Xuexitong-mcp |
| Star | 9（2026-10 抓取） |
| 主语言 | Python（>=3.10） |
| License | MIT |
| 最近提交 | 2026-09-15 |
| 项目类型 | 只读信息获取（MCP Server + tkinter 桌面悬浮窗，无写操作） |
| 与「信息获取」需求契合度 | ★★★★★ |
| 代码规模 | 14 文件 / 2527 行 Python（client.py 947、widget.py 722、server.py 497、tests 314、入口 35+7） |

## 一句话定位

把学习通 Web 端的「课表 / 课程 / 资料 / 作业 / 考试 / 章节进度 / 通知 / 云盘」封装成 16 个**纯查询语义**的 MCP 工具，`client.py` 是接口层（只取数、只解析），`server.py` 是渲染层（结构化数据→可读文本），附带一个复用同一数据层的 tkinter 悬浮窗；README 明确声明「不提供签到/刷课/答题等任何写入功能」。

## 覆盖的信息域

| 业务域 | 支持 | 实现方式（接口/页面解析） | 备注 |
|---|---|---|---|
| 课程列表 | ✅ | GET `courselistdata` 返回 HTML，正则抽 `stucoursemiddle?courseid=&clazzid=&cpi=` 链接并去重（client.py:89-113, 490-505） | 课名取链接**之后** 1600 字符窗口里的 `course-name[title]`，老师取 `p.overHidden2` |
| 章节与任务点 | ✅ | GET `studentcourse` 页面解析：总进度正则 `已完成任务点: <span>N</span>/M`，一级章 `catalog_num`+`catalog_name`，二级节 `chapter_item`+`catalog_sbar`+`icon_yiwanc`/`catalog_points_yi`（client.py:827-877） | 有 `get_progress_overview` 做全课程总览（逐课容错） |
| 作业列表/详情 | ✅ | 列表 GET `mooc2/work/list`（enc=workEnc）+ 详情复用列表条目 `data` 属性直链，strip_tags 后正则取题量/满分/作答起止/得分（client.py:691-746） | 详情页只有 `MM-DD HH:MM`，年份按「离今天最近的年份」补（client.py:254-272） |
| 考试安排 | ✅ | GET `mooc1-api.../examcode/examlist`，抽 `<tr class="dataTr">` 的 td 文本（client.py:816-825） | 全校考试表，非按课程；`len(tds)>=9` 才收 |
| 通知 | ✅ | POST `notice.chaoxing.com/pc/notice/getNoticeList`，游标 `lastValue` 翻页，最多 5 页≈100 条（client.py:879-915） | 列表 `content` 就是全文，无需详情页；服务端 `kw` 参数实测无效，关键词在客户端过滤 |
| 课程资料 | ✅ | GET `stu-datalist` 解析 `<dt onclick="toOpen(...)">`（client.py:116-128, 615-622）；`downloadData` 302 → CDN 流式下载（659-689） | 递归搜索最多下钻 2 层、上限 50 条；CDN 必须带 `Referer: https://pan-yz.chaoxing.com/` |
| 课表 | ✅ | POST `kb.../getMyLessons`，不带参数只返回当前周，`{"week": N}` 取指定周，逐周合并成全学期（client.py:553-613） | 另可导出 RFC 5545 `.ics`（client.py:291-333），日期/节次取自服务端 `firstWeekDate` + `lessonTimeConfigArray` |
| 云盘 | ✅ | GET `pan-yz.cldisk.com/pcuserpan/index` 取 JS 常量 `encstr/rootdir/currentPuid`，再 GET `/opt/listres`（client.py:917-947） | **仅列表**，不提供云盘文件下载（README「已知限制」） |
| 消息/IM | ❌ | 无实现 | README 明确：`im.chaoxing.com/webim/me` 是 WebSocket 应用，程序化访问返回错误页，未支持 |

## 关键接口（从代码提取，注明文件:行）

`client.py` 里 13 个 `URL_*` 常量（第 43-55 行）逐个列出：

| 用途 | 方法 | URL / 路径 | 关键参数 | 出处 |
|---|---|---|---|---|
| 登录 | POST | `https://passport2.chaoxing.com/fanyalogin`（`URL_LOGIN`） | `fid=-1`、`uname`=AES(手机号)、`password`=AES(密码)、`refer=https%3A%2F%2Fi.chaoxing.com`、`t=true`、`forbidotherlogin=0`、`validate=""`、`doubleFactorLogin=0`、`independentId=0` | client.py:43, 424-438 |
| 个人资料 / 登录探测 | GET | `https://i.chaoxing.com/base`（`URL_BASE`） | 无参数；从 HTML 正则取 `账号：`、`#siteName` title、`var uid`、`fid` | client.py:44, 450-465, 529-551 |
| 课表 | POST | `https://kb.chaoxing.com/pc/curriculum/getMyLessons`（`URL_SCHEDULE`） | 空表单=当前周；`week=<N>`=第 N 周 | client.py:45, 553-569 |
| 课程列表 | GET | `https://mooc2-ans.chaoxing.com/mooc2-ans/visit/courselistdata`（`URL_COURSELIST`） | `courseType=1`、`courseFid=<fid>`、`courseTeacherid=0`、`courseOrderBy=0` | client.py:46, 500-502 |
| 课程中间页（取签名） | GET | `https://mooc1.chaoxing.com/visit/stucoursemiddle`（`URL_STUMIDDLE`） | `courseid`、`clazzid`、`cpi`、`ismooc2=1`、`v=2` | client.py:47, 523-527 |
| 资料列表 | GET | `https://mooc2-ans.chaoxing.com/mooc2-ans/coursedata/stu-datalist`（`URL_DATALIST`） | `courseid`、`clazzid`、`cpi`、`ut=s`；下钻追加 `dataId=<id>`、`enc=<folder enc>` | client.py:48, 615-622 |
| 资料下载 | GET（302） | `https://mooc1.chaoxing.com/coursedata/downloadData`（`URL_DOWNLOAD`） | `dataId`、`classId`、`cpi`、`courseId`、`ut=s`；必须 `allow_redirects=False` 拿 302 Location，再带 `Referer: https://pan-yz.chaoxing.com/` 请求 CDN | client.py:49, 659-689 |
| 作业列表 | GET | `https://mooc1.chaoxing.com/mooc2/work/list`（`URL_WORKLIST`） | `courseId`、`classId`、`cpi`、`ut=s`、`openc`、`enc=<workEnc>`、`t=<毫秒>`、`stuenc=<页面 enc>`、`isdisplaytable=2` | client.py:50, 709-712 |
| 作业详情 | GET | 列表条目 `<li onclick="goTask(this);" data="...">` 的直链（形如 `mooc-ans/mooc2/work/task?...`，自带独立 enc） | 直接复用列表返回的 url，无需再拼签名 | client.py:729-746 |
| 考试列表 | GET | `https://mooc1-api.chaoxing.com/exam-ans/exam/test/examcode/examlist`（`URL_EXAMLIST`） | 无参数 | client.py:51, 816-825 |
| 章节与任务点 | GET | `https://mooc2-ans.chaoxing.com/mooc2-ans/mycourse/studentcourse`（`URL_CHAPTER`） | `courseid`、`clazzid`、`cpi`、`enc=<页面 enc>`、`openc`、`fromMiddle=1`、`ut=s`、`t=<毫秒>` | client.py:52, 834-837 |
| 通知列表 | POST | `https://notice.chaoxing.com/pc/notice/getNoticeList`（`URL_NOTICELIST`） | `type=0`、`notice_type=0`、`lastValue=<游标>`、`sort=0`、`folderUUID=""`、`kw=""`、`startTime=""`、`endTime=""`、`gKw=""`、`gName=""`、`year=""`、`tag=""`、`fidsCode=""`、`filterSenderPuids=""`、`filterTags=""` | client.py:53, 900-904 |
| 云盘首页（取签名） | GET | `https://pan-yz.cldisk.com/pcuserpan/index`（`URL_PAN_INDEX`） | 无参数；从页面 JS 抽 `const encstr`、`const rootdir`、`const currentPuid` | client.py:54, 922-927 |
| 云盘列表 | GET | `https://pan-yz.cldisk.com/opt/listres`（`URL_PAN_LIST`） | `puid`、`shareid=0`、`parentId=<rootdir 或文件夹 id>`、`page=1`、`size=100`、`enc=<encstr>`、`filterType=""`、`orderField=""`、`orderType=""`；带 `Referer: URL_PAN_INDEX` | client.py:55, 929-932 |

MCP 工具层（`server.py`，`FastMCP("xuexitong")`，共 16 个 `@mcp.tool()`）：

- `login(phone="", password="")` — server.py:42-56。成功后 `fetch_profile()` 回填姓名。
- `get_profile()` — server.py:59-75。返回姓名/学校/uid/fid/学年学期；注释说明学号接口已停用故不含学号。
- `get_schedule(week: int = 0)` — server.py:78-140。`week=0` 走 `fetch_schedule_full()` 全学期汇总，否则单周并附真实日期。
- `export_schedule_ics(save_dir, filename="课表.ics")` — server.py:143-168。写本地 `.ics`，每节课带 `TRIGGER:-PT30M` 提醒。
- `list_courses()` — server.py:171-185。输出 `课名 | 老师 | courseid/clazzid/cpi`。
- `list_materials(course, folder_data_id=0, folder_enc="")` — server.py:190-217。文件夹条目回显可继续下钻的 `dataId/enc`。
- `find_materials(course, keyword, max_depth=2)` — server.py:220-244。递归搜文件名/文件夹名（不分大小写）。
- `download_material(course, data_id, save_dir, filename="")` — server.py:247-262。流式写盘。
- `list_homework(course)` — server.py:267-293。序号/作业名/状态 + 完成进度。
- `get_homework_detail(course, index)` — server.py:296-324。题量/满分/作答起止/得分，序号越界返回提示。
- `get_homework_deadlines(course="", horizon_days=90)` — server.py:327-356。逐份拉详情页取截止时间，按「未来近→远 / 已过期 / 未知」排序。
- `get_progress_overview()` — server.py:359-387。全课程任务点进度，未完成多的排前。
- `list_exams()` — server.py:390-406。取 `tds[1..7]`：名称/时间/时长/考试状态/作答状态/分数/方式。
- `list_chapters(course)` — server.py:409-433。章节树 + 每节任务点状态。
- `list_notices(unread_only=False, limit=20, keyword="")` — server.py:438-465。正文摘要截 160 字。
- `list_pan_files(folder_id="")` — server.py:468-488。根目录/子文件夹下钻。

## 登录与会话

- 登录方式（账号密码 / 短信 / 扫码 / cookie 导入）：**仅账号密码**（`login` 工具 / 环境变量 / `config.json`，优先级见 client.py:395-408）。无扫码、无短信、无 cookie 导入工具；但 cookie 文件存在时会自动加载复用（client.py:387-392）。
- 是否 AES 加密、密钥：**是**。`AES_KEY = AES_IV = b"u2oh6Vu^HWe4_AES"`（client.py:41），AES-128-CBC + PKCS7 填充 + base64，手机号与密码都加密后作为 `uname`/`password` 提交（client.py:62-65, 428-429）。逆向自 `passport2` 的 login.js；`aes_decrypt` 只用于单测。
- 会话持久化方式：`requests.Session` 的 cookie 序列化成 `{name: value}` JSON 存 `config_dir/session_cookies.json`（client.py:410-416），跨进程复用；`ensure_login()` 用 `GET i.chaoxing.com/base` 的 URL/正文标记 `LOGIN_MARKERS` 判断失效并自动重登（client.py:57, 450-465）；登录探测结果缓存 300 秒（client.py:33）。`get`/`post` 包装层检测到登录跳转会强制重登并**重放一次**（client.py:472-486）。
- 关键文件：`xuexitong_mcp/client.py`（接口层）、`xuexitong_mcp/server.py`（工具层）、`xuexitong_mcp/widget.py`（悬浮窗，直接复用 client 不经 MCP）、`config.example.json`、`session_cookies.json`（`.gitignore` 排除）。

## 架构与工程质量

- 目录结构：`xuexitong_mcp/{client,server,widget,__main__}.py` + 兼容入口 `xuexitong_server.py` + `tests/run_tests.py` + `pyproject.toml`（两个 console script：`Xuexitong-mcp`、`xuexitong-assistant`）。分层干净：client 返回结构化 dict，server 只负责文案渲染。
- 依赖：`requests>=2.28`、`pycryptodome>=3.18`、`mcp>=1.0`；悬浮窗零新增依赖（标准库 tkinter）。
- 测试：`tests/run_tests.py`（314 行，19 个测试函数）覆盖 AES 往返/确定性、HTML 解析（课程、资料、作业详情、隐藏域）、周次展开压缩、`.ics` 生成、文件名安全化、widget 纯逻辑；**不联网**，无任何接口层集成测试，真实可用性依赖 README 声称的「2026-09 真机实测」。
- 文档质量：**很高**。README 有 16 工具表、用法示例、凭据优先级、客户端配置三种写法、会话安全设计，以及折叠的「技术原理（逆向备忘）」逐接口记录协议坑（课表不带参数只返回当前周、`dayOfWeek` 1 基、enc 必须用 `workEnc`、CDN 裸 UTF-8 filename* 等），并单列「已知限制」9 条。对二次开发是最有价值的部分。

## 可复用性评估

**优点**

- 信息域覆盖最全且**全部只读**：课程、章节、作业（含截止/得分）、考试、通知、资料、课表、云盘一次到位，正好对应本项目的 5 个核心域。
- 协议细节被完整趟平并写进 README：AES 登录、`workEnc` 与 `stuenc` 的配合、`getMyLessons` 的按周分页、`downloadData` 的 302 + Referer 要求、云盘 `encstr` 会话级签名——这些坑自己踩要花很久。
- 分层可直接借用：`ChaoxingClient` 不依赖 MCP，可单独作为 Python 库（悬浮窗就是这么用的），`parse_*` 全是纯函数且可单测。
- 工程细节成熟：5 分钟课程缓存/2 分钟作业缓存/10 分钟全学期课表缓存、429/502/503/504 指数退避、登录失效自动重登一次、流式下载 + 文件名防穿越、时间戳统一按北京时间。
- MIT 许可，商用/改造无障碍。

**局限 / 坑**

- **无消息/IM 能力**，也无成绩单（`stat2-ans.chaoxing.com/study-data` 对程序化访问 403）、无学号（接口停用）、无课程讨论区、云盘只能列不能下——若需求包含「通知之外的师生消息」，这里缺口明显。
- **纯账号密码登录**，没有扫码/短信/双因子路径；触发验证码即失败（README 自述），对批量或异地部署不友好。
- **解析全部基于正则 + 服务端渲染页面**，页面改版即失效；README 也承认「学习通改版接口时需要更新解析」。作业详情不同题型结构不同，取不到就留空，`get_homework_deadlines` 会把它们标成「截止未知」。
- 只读声明与实现有一处措辞不符：`fanyalogin`、`getMyLessons`、`getNoticeList` 都是 **POST**（README 写「不提交任何表单」），但确实都是查询语义，无任何课程数据写入——按「只读获取信息」定位使用没有问题。
- 无风控节流：README 明说「不主动加请求间隔」，`get_homework_deadlines` / `get_progress_overview` 会逐课逐份打请求，账号多课时有被风控的实际风险。
- 无 MCP HTTP 传输、无鉴权层，只能本机 stdio 起进程；也没有 Docker/服务化封装。

## 结论

**可以直接当「学习通信息获取接口层」用，而且是本批次里最合适的起点。** 做法上建议只取 `xuexitong_mcp/client.py`（MIT，无 MCP 依赖），把 `server.py` 的文案层丢掉，换成自己的 REST/gRPC 封装：接口层已经把登录、重登、缓存、解析、下载全部封好，5 个核心域（课程/作业/考试/通知/资料）加课表、章节、云盘都是现成的。

缺的东西按优先级：① 消息/IM（本项目完全空白，只能靠 04 号卡片那类方案补）；② 扫码登录与验证码兜底；③ 请求节流/风控退避（现在是「靠调用方自觉」）；④ 成绩单与讨论区；⑤ 页面改版后的解析回归测试（现有单测只测纯函数，不校验真实页面样本）。补齐前 3 项，它就够格做生产级信息层的底座。
