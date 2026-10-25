# Han-maker-wp/chaoxing-mcp

| 项 | 内容 |
|---|---|
| 仓库地址 | https://github.com/Han-maker-wp/chaoxing-mcp |
| Star | 8（2026-10 抓取） |
| 主语言 | Python（>=3.10） |
| License | MIT |
| 最近提交 | 2026-09-19 |
| 项目类型 | 只读信息获取（单文件 MCP Server，作业为主） |
| 与「信息获取」需求契合度 | ★★☆☆☆ |
| 代码规模 | 6 文件 / 393 行 Python（全部逻辑在 server.py 单文件） |

## 一句话定位

一个「只解决查作业」的单文件 MCP Server：手写 JSON-RPC stdio 传输，5 个直连接口（登录、课程、单课作业、全课程作业扫描、任意页面取文本）加 1 个配置工具，作业列表依赖**人工从浏览器抄 `stuenc/enc` 预置**；无考试、无通知、无资料、无课表、无章节。

## 覆盖的信息域

| 业务域 | 支持 | 实现方式（接口/页面解析） | 备注 |
|---|---|---|---|
| 课程列表 | ✅ | POST `mooc1-1.chaoxing.com/visit/courselistdata`，按 `<li class="course ` 切块正则抽 `courseId/clazzId/personId/title`（server.py:142-156） | 用 POST 而非 README 里其他项目用的 GET `mooc2-ans` 版本，参数也不同（`digest=_all`） |
| 章节与任务点 | ❌ | 无 | — |
| 作业列表/详情 | 部分 | GET `mooc1.chaoxing.com/mooc2/work/list`（server.py:227-230, 251-254），正则 `<li ... data="...work/task..." aria-label="标题;状态">` 解析标题/状态/剩余时间/workId/answerId（159-178） | **必须先在 `enc_map.json` 里有该课的 `stuenc`+`work_enc`**，否则直接返回「no cached enc」；没有作业详情页解析，只给出 `detail_url` |
| 考试安排 | ❌ | 无 | — |
| 通知 | ❌ | 无 | — |
| 课程资料 | ❌ | 无专门接口 | 可用 `xt_page_text` 抓 `stu-datalist` 页面的纯文本，但拿不到 `dataId/enc`，无法下载 |
| 课表 | ❌ | 无 | — |
| 云盘 | ❌ | 无 | — |
| 消息/IM | ❌ | 无 | — |

## 关键接口（从代码提取，注明文件:行）

| 用途 | 方法 | URL / 路径 | 关键参数 | 出处 |
|---|---|---|---|---|
| 登录 | POST | `https://passport2.chaoxing.com/fanyalogin` | `fid=-1`、`uname`=AES(手机号)、`password`=AES(密码)、`refer=http%3A%2F%2Fi.mooc.chaoxing.com`、`t=true`、`forbidotherlogin=0`、`validate=""`、`doubleFactorLogin=0`、`independentId=0`、`independentNameId=0` | server.py:124-129（`ensure_session`）、186-191（`tool_login`） |
| 登录前置页（拿 cookie） | GET | `https://passport2.chaoxing.com/login` | 无 | server.py:123, 185 |
| 登录态探测 | GET | `https://i.chaoxing.com/base` | 无；判定 = 最终 URL 不含 `passport2.chaoxing.com` | server.py:107-112 |
| 课程列表 | POST | `https://mooc1-1.chaoxing.com/visit/courselistdata` | form：`courseType=1`、`courseFolderId=0`、`courseFolderSize=-1`、`digest=_all` | server.py:142-145 |
| 作业列表（单课） | GET | `https://mooc1.chaoxing.com/mooc2/work/list` | `courseId`、`classId`、`cpi`、`ut=s`、`stuenc=<预置>`、`enc=<预置 work_enc>` | server.py:227-230 |
| 作业列表（全课程扫描） | GET | 同上，逐课循环 | 只扫「已缓存 enc」的课程，跳过其余 | server.py:240-264 |
| 任意页面取文本 | GET | 用户传入的任意 URL | 无校验；去 script/style/标签后截 6000 字符 | server.py:276-284 |

MCP 工具清单（`TOOLS` dict，server.py:287-330；`tools/call` 分发在 346-368）：

- `xt_login` — 无参数，显式重登并落 cookie（server.py:288-294）。
- `xt_courses` — 无参数，列出课程并标记哪些已缓存 enc（295-299）。
- `xt_homework(course)` — `course` 为课名子串或 courseId，必填（300-308）。
- `xt_homework_all` — 无参数，扫全部有 enc 的课程，高亮「未交」（309-313）。
- `xt_seed_enc(course_id, stuenc, work_enc)` — 三个必填字符串，把签名写进 `enc_map.json`（314-322）。
- `xt_page_text(url)` — `url` 必填，带登录态抓任意学习通页面（323-329）。

传输层是自己手写的换行分隔 JSON-RPC（server.py:333-393），`initialize` 返回 `protocolVersion: "2024-11-05"`、`serverInfo.name = "chaoxing-mcp"`，只实现 `initialize` / `tools/list` / `tools/call` / `ping` 四个方法。

## 登录与会话

- 登录方式（账号密码 / 短信 / 扫码 / cookie 导入）：**账号密码**，且凭据来源很特殊——`XT_PHONE`/`XT_PASSWORD` 环境变量，或 `XT_ACCOUNT_FILE` 指定的 markdown 文件，或默认读 `../账号信息.md` 并用正则 `账号（手机号）\s*\|\s*(\d+)` / `密码\s*\|\s*(\S+)` 解析（server.py:53-67）。cookie 文件存在时会直接复用（73-85）。
- 是否 AES 加密、密钥：**是**。`KEY = b"u2oh6Vu^HWe4_AES"`（server.py:43），AES-128-CBC + PKCS7 + base64，key=iv，`aes_enc` 在 48-50 行。
- 会话持久化方式：`cookies.json`，按 domain 分组存 `{domain: {name: value}}`（server.py:88-92），加载时逐条 `cookies.set(domain=...)`（77-84）。`_session` 进程内单例，每次工具调用先 `logged_in()` 探测，失效自动重登（115-133）。另设 `s.trust_env = False` 避免本地代理干扰（75）。
- 关键文件：`server.py`（全部逻辑）、`cookies.json`（登录态）、`enc_map.json`（`{courseId: {stuenc, work_enc, added}}`，136-139）、`AGENTS.md`（给 AI 的安装向导）。

## 架构与工程质量

- 目录结构：极简单文件——`server.py` + `README.md` + `AGENTS.md` + `requirements.txt` + `LICENSE`。无包结构、无分层。
- 依赖：`requests>=2.28`、`pycryptodome>=3.15`；MCP 协议自己实现，不依赖官方 SDK（README 以此为卖点）。
- 测试：**无任何测试文件**。
- 文档质量：README 是面向学生的营销式文案（有「为什么选这个」对比表、「老实说的部分」），工具表标注了只读风险等级；`AGENTS.md` 是一份很完整的「让 AI 自己安装自己」的 7 步向导（含各客户端配置路径、ZCode 的 `mcp.servers` 双层键坑、enc 一次性配置流程），工程可用性好但**协议细节文档明显弱于 01 号项目**，没有逐接口的参数/坑记录。

## 可复用性评估

**优点**

- 单文件 393 行，读完即可改，零框架心智负担；手写 MCP 传输层可以整段抄去别的项目。
- 作业列表解析思路清楚：用 `<li>` 的 `aria-label` 一次拿到「标题;状态」，再从正文正则提「剩余N小时」，比逐字段定位更抗改版（server.py:159-178）。
- `robust()` 对 `mooc1-1.chaoxing.com` 首连 RST 做 4 次退避重试（95-104），这是实测出来的真实坑，值得借鉴。
- 明确不提供提交能力，README 写「提交按钮永远在你手里」，定位与本项目一致。

**局限 / 坑**

- **信息域太窄**：只有课程 + 作业，通知/考试/资料/课表/章节/云盘/消息全缺，作为「信息获取接口层」缺口达 7/9。
- **作业依赖人工预置 enc**：`stuenc`/`work_enc` 必须用户自己开浏览器从 URL 里抄（README「enc 参数：装完只差这一步」）。而 01 号项目证明这两个值可以从课程中间页隐藏域 `workEnc`/`enc` **自动**取到——本项目这一步是纯手工，无法无人值守。
- `xt_page_text(url)` 接受**任意 URL 且无域名白名单**，带登录态 GET，返回纯文本。这既是「通用页面抓取」的灵活性来源，也是风险点：可被诱导请求非学习通地址（SSRF 面），且没有像 03 号项目那样对 `studentstudyajax`、`/multisetlog` 等路径做屏蔽。
- 凭据可能落在 markdown 明文里（`账号信息.md`），且 `cookies.json`、`enc_map.json` 明文落盘，无加密、无权限收紧。
- 无缓存、无节流、无请求预算；`xt_homework_all` 逐课串行打请求。
- 无作业详情解析，只有 `detail_url`，截止时间/得分需要模型自己再调 `xt_page_text` 猜。
- 无测试、无 CI。

## 结论

**不能直接当信息获取接口层用，但可作为「最小可用参考实现」和局部代码来源。** 它验证了两件对本项目有用的事：① 学习通作业列表确实只认 `workEnc`+页面 `enc` 这一对签名；② 手写 stdio JSON-RPC 足够撑起一个 MCP Server。

缺的东西：通知、考试、资料、课表、章节、云盘、消息全部没有；作业签名需要人工预置（这是硬伤，直接导致无法做自动化采集）；无缓存/节流/测试。如果本项目要的是「只读信息层」，它的价值主要在 `parse_work_list` 的解析思路、`robust` 重试策略和 MCP 传输骨架，而不是整体复用。
