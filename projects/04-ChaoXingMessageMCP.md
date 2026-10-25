# XueQian17654/ChaoXingMessageMCP

| 项 | 内容 |
|---|---|
| 仓库地址 | https://github.com/XueQian17654/ChaoXingMessageMCP |
| Star | 0（2026-10 抓取） |
| 主语言 | JavaScript（Node >= 20，ESM） |
| License | MIT |
| 最近提交 | 2026-10-09 |
| 项目类型 | 只读信息获取（浏览器自动化 + IM 消息解码，MCP Server） |
| 与「信息获取」需求契合度 | ★★☆☆☆（仅消息域，但该域别无他选） |
| 代码规模 | 15 文件 / 1526 行 `.mjs`（chaoxing.mjs 351、decode.mjs 204、mcp.mjs 194、browser.mjs 147、tools.mjs 145、sync.mjs 142、config.mjs 109、store.mjs 108、cli.mjs 107） |

## 一句话定位

唯一一个专门做「学习通消息」的只读 MCP：用 `playwright-core` 驱动本机 Chrome/Edge 登录，进入 `fe.chaoxing.com` 的 webim iframe，从页面 Vue/pinia store 读会话列表（刻意不点会话以免清未读），再用页面内 `fetch` 拿 IM token、请求环信 `messageroaming`，最后**手工解 protobuf** 还原正文与签到/投票/文件/话题卡片；暴露 3 个工具：列会话、搜消息、取上下文。

## 覆盖的信息域

| 业务域 | 支持 | 实现方式（接口/页面解析） | 备注 |
|---|---|---|---|
| 课程列表 | ❌ | 无 | 只认「会话」，不解析课程实体 |
| 章节与任务点 | ❌ | 无 | — |
| 作业列表/详情 | ❌ | 无 | 群里可能有人贴作业链接，但只是文本 |
| 考试安排 | ❌ | 无 | — |
| 通知 | 部分 | 只覆盖**群消息里的课程通知卡片**（`att_chat_course` → `atypeName` 含签到/投票/选人，decode.mjs:157-171） | 不是 `notice.chaoxing.com` 通知中心；系统通知/学校公告拿不到 |
| 课程资料 | ❌ | 无下载 | 文件消息只能拿到名字与大小（`att_clouddisk`，decode.mjs:143-146），没有下载链接解析 |
| 课表 | ❌ | 无 | — |
| 云盘 | ❌ | 无 | — |
| 消息/IM | ✅ | 页面 store 读会话 + 环信 `messageroaming` 拉历史 + protobuf 解码（chaoxing.mjs:174-265, decode.mjs:81-133） | 每个会话每次只拉最近 50 条（`fetchRoaming` 默认 `count = 50`），靠多轮同步累积 |

## 关键接口（从代码提取，注明文件:行）

| 用途 | 方法 | URL / 路径 | 关键参数 | 出处 |
|---|---|---|---|---|
| 登录态探测 | GET（context.request，带 cookie） | `https://i.chaoxing.com/base/getNoticeCount` | 无；响应以 `{` 或 `[` 开头即视为已登录 | chaoxing.mjs:20, 97-104 |
| 登录页 | 浏览器导航 | `https://passport2.chaoxing.com/login` | 填 `input[type=password]` + `#phone/input[name=uname]`，点 `#loginBtn` 或「登录」 | chaoxing.mjs:18, 110-127 |
| 个人空间（进消息入口） | 浏览器导航 | `https://i.chaoxing.com/base` | 依次尝试 `[role=menuitem]:has-text("消息")` 等选择器点击，等 iframe 出现 | chaoxing.mjs:19, 136-166 |
| 会话列表 | 页面内 `frame.evaluate` | webim iframe（`fe.chaoxing.com/front/webim`）的 Vue 实例 | 读 `app.config.globalProperties.$pinia.state.value.conversation.conversations`，取 id/name/isGroup/unread/lastMessageId/lastMessageTimestamp | chaoxing.mjs:21, 174-190 |
| IM token | GET（页面内 `fetch`，`credentials: include`） | `https://learn.chaoxing.com/apis/user/getUserImToken?crossOrigin=true` | 取 `json.msg.hxToken` 作 Bearer | chaoxing.mjs:344-351 |
| 消息漫游地址识别 | `addInitScript` 劫持 XHR/fetch | 运行时从页面请求里筛出 `easemob.com` 的 URL，再正则拆 `https://<host>/<org>/<app>/users/<uid>/messageroaming` | 必须在页面导航**之前**注入，否则漏掉启动请求；环信按服务分域名，猜错 404 | chaoxing.mjs:301-313, 319-341, 36-56 |
| 拉历史消息 | POST（页面内 `fetch`，`Bearer <hxToken>`） | `<识别出的环信 roamingUrl>`（**非固定域名，运行期决定**） | body：`queue`（群 `id@conference.easemob.com` / 私聊 `id` 或 `id@easemob.com`，依次试）、`start:-1`、`pull_number:<N>`、`is_positive:false`、`msgType:""`、`end:-1`、`startTime:null`、`endTime:null`、`userId:null`；header 必须 `Accept: application/json, text/plain, */*`（否则中文变问号） | chaoxing.mjs:206-265 |
| 用户号→姓名 | GET（页面内 `fetch`） | `https://im.chaoxing.com/webim/user/getUserInfoByTuid?crossOrigin=true&tuid=<uid>` | `credentials: include` | chaoxing.mjs:273-292 |

MCP 工具（`mcp.mjs:23-80`，实现 `tools.mjs`，本地 JSON 库读取）：

- `list_conversations` — 无参数，返回 `conversations[]`（id/name/teacher/unread/lastMessageTimestamp/messageCount）+ `lastSyncAt`（tools.mjs:35-43）。
- `search_messages` — `query`/`startTime`/`endTime`/`sessionId`/`limit`(默认 50，上限 500)/`force`，文本匹配「正文+发送人+课程名」，结果按时间倒序（tools.mjs:52-91）。
- `get_context` — `messageId`（必填）+ `before`/`after`（默认各 10，上限 200），返回按时间升序的消息与 `anchor:true`（tools.mjs:100-133）。

协议层是手写 stdio JSON-RPC（`mcp.mjs:103-160`，默认 `protocolVersion: "2025-06-18"`），只用 `playwright-core` 一个依赖，不装官方 SDK 也不下载浏览器。

## 登录与会话

- 登录方式（账号密码 / 短信 / 扫码 / cookie 导入）：**浏览器表单登录**（账号密码写在 `config.json` 的 `user.phone/password`，由 `npm run set-user` 写入）。不实现 AES、不碰 cookie 库——登录与鉴权全部交给真实浏览器。
- 是否 AES 加密、密钥：**项目内没有任何 AES 实现**。`fanyalogin` 的 AES 由学习通页面自己的 JS 完成，本项目只是填表点按钮。
- 会话持久化方式：`chromium.launchPersistentContext(userDataDir)`（browser.mjs:76-92），登录态留在 `user-profile/` 目录；`idleCloseMinutes`（默认 10 分钟）空闲自动关浏览器。业务数据另存 `messages/_index.json` + `messages/<会话id>.json`，`syncTtlSeconds`（默认 60 秒）内不重复拉（sync.mjs:78-95）。401 时 `forgetToken()` 让下次重取 token（chaoxing.mjs:80-82, 258-261）。
- 关键文件：`src/chaoxing.mjs`（登录/进 IM/拉漫游）、`src/decode.mjs`（protobuf 解码，字段表在文件头注释里）、`src/sync.mjs`（同步合并）、`src/store.mjs`（本地 JSON）、`src/browser.mjs`（浏览器生命周期）、`src/mcp.mjs`（MCP 层）。

## 架构与工程质量

- 目录结构：`src/` 平铺 10 个模块，职责清晰（config/browser/chaoxing/decode/sync/store/tools/mcp/cli/init-config），MCP 与 CLI 共用 `tools.mjs`，避免两套逻辑。
- 依赖：仅 `playwright-core ^1.61.1`（约 12 MB，不含浏览器），回退链 `config.chromePath → Chrome → Edge`，覆盖 Win/macOS/Linux 常见路径（browser.mjs:12-52）。
- 测试：**无测试文件、无 CI**。
- 文档质量：中上。README 有工具表、配置表、数据落盘结构、三种客户端配置（含 DSH 的 `insert` 写法），以及一段「它是怎么做到的」把 5 个关键坑讲清楚了（不能用 URL 判断登录态、消息面板在跨域 iframe、不点会话以免清未读、正文走 protobuf 不走 DOM、`Accept` 头影响中文编码）。`decode.mjs` 头部注释给出了实测出的 protobuf 字段表（f1 id / f2 from / f3 to / f4 时间戳 / f6 正文容器 / f5 ext），这是最难复现的知识。

## 可复用性评估

**优点**

- **消息域唯一可用实现**：01/02/03 号项目都明确不做 IM，这个项目把「怎么拿学习通群消息」整条链路走通了，且是只读的——不点会话、不发消息、不标已读。
- protobuf 解码器（`decode.mjs`）可独立复用：`readVarint`/`parseFields` 是通用 protobuf wire 解析，字段表是实测结论，签到/投票/选人/文件/话题五类卡片的识别规则都在 `messageKind` 里。
- 三个工具的设计对 LLM 友好：字段路径写死（`hits[].messageId`）、时间接受秒/毫秒/ISO、`limit` 有上限、`get_context` 只需 messageId 由服务端反查会话。
- 反脆弱细节做得细：`queue` 格式群聊/私聊不同就「按可能性依次试并记住成功的那个」（`queueFormat`，chaoxing.mjs:192-225）；`Accept` 头导致中文变问号的坑有注释说明。

**局限 / 坑**

- **只有消息，没有课程/作业/考试/通知中心/资料**，作为「信息获取接口层」缺口 8/9。且它拿到的「通知」只是群里的课程卡片，与 `notice.chaoxing.com` 通知中心是两套东西。
- **强依赖真实浏览器**：需要本机装 Chrome/Edge、要 GUI 环境（`headless` 可开但仍是完整 Chromium），无法在无头服务器上轻量跑；每次同步要起浏览器、等 iframe 加载，延迟远高于纯 HTTP 方案。
- **耦合页面内部结构**：会话列表读 Vue/pinia 的 `state.value.conversation.conversations`、iframe 里等 `.message-list`、登录靠 `#loginBtn` 选择器——学习通前端一改版就断，比 HTTP 接口层更脆。
- **只拉最近 50 条/会话/次**（`fetchRoaming` 的 `count = 50`），`start:-1, is_positive:false` 只取最新；历史要靠多轮同步慢慢累积，首次使用看不到早期消息。
- 消息漫游 URL 是**运行期从页面请求里嗅探**出来的，不是固定常量，因此无法脱离浏览器直接复用这条链路；环信域名猜错直接 404（注释已说明）。
- 附件（文件消息）只解出名字/大小，不给下载地址；图片/语音只有 URL 兜底文本。
- 无测试、无 CI、无节流；`config.json` 里明文存手机号密码。

## 结论

**不能当通用的信息获取接口层，但可以作为「消息域」的唯一补位模块。** 如果本项目需要「只读获取学习通消息/群通知」，这是目前唯一可用的方案，建议把 `decode.mjs`（protobuf 解码 + 卡片分类）和 `chaoxing.mjs` 的 `parseEasemobUrls`/`postRoaming` 抽出来，嵌到 01 号项目的 Python 客户端旁边（或独立成一个 Node 侧服务），而不是整个接管。

缺的东西：① 课程/作业/考试/通知中心/资料全部没有，必须与 01 或 03 号项目组合使用；② 无浏览器环境下不可用（这是架构性限制）；③ 历史消息深度只有 50 条/轮；④ 无测试、无节流、页面改版风险高；⑤ 附件不可下载。用它的前提是接受「浏览器进程常驻」这个成本。
