# alanmacX/Chaoxing-Assignment-API

> 本卡片基于 `repos/Chaoxing-Assignment-API` 全部源码（`src/` 8 个文件共 1,021 行，另有 240 行 `docs/openapi.yaml`）核对。它封装的是**「扫码登录 + 课程列表 + 作业列表」**三个上游接口，对外暴露 REST；**完全不涉及题目内容**。

| 项 | 内容 |
|---|---|
| 仓库地址 | https://github.com/alanmacX/Chaoxing-Assignment-API |
| Star | 0（2026-10 抓取） |
| 主语言 | JavaScript（Node.js ≥ 20，ESM） |
| License | MIT |
| 最近提交 | 2026-05-07（仓库 git 记录 `e3f2b46 Add MIT license`，提交时间 2026-05-08 01:12 +0800） |
| 项目类型 | 只读信息获取（自建 REST 服务，上游全部 `GET`/登录 `POST`，无业务写操作） |
| 与「信息获取」需求契合度 | ★☆☆☆☆（题目维度为 0；作业清单维度 ★★★☆☆） |
| 代码规模 | 16 文件；`src/` 1,021 行 JS（`client.js` 269、`app.js` 231、`cookie-jar.js` 202、`parser.js` 155、`file-session-store.js` 74、`assignment-filter.js` 43、`config.js` 28、`index.js` 19）+ `test/` 154 行 + `docs/openapi.yaml` 240 行 |

## 一句话定位

把学习通「扫码登录 → 课程列表 → 作业列表」封成一个**与语言无关的 REST 服务**（默认 `127.0.0.1:8787`），服务端替你保存 Cookie，调用方只要 `POST /v1/sessions/qr` 拿二维码、轮询到 `confirmed`，再 `GET /v1/sessions/{id}/assignments` 拿作业清单。

## 覆盖的信息域

| 业务域 | 支持 | 实现方式（接口/页面解析） | 备注 |
|---|---|---|---|
| 课程列表 | ✅ | `GET https://mooc1-api.chaoxing.com/mycourse/backclazzdata?view=json&mcode=&rss=1`，JSON 解析（`src/chaoxing/client.js:6`、`:109-118`；`src/chaoxing/parser.js:3-30`） | 只取 `cataid === '100000002'` 的频道；`classId` 取 `channel.key`（与 `homework-checker` 取 `content.id` 不同，**两者不一致，未验证哪个是当前真实字段**） |
| 章节与任务点 | ❌ | — | 未实现 |
| 作业列表/详情 | 部分（**仅列表**） | `GET https://mooc1-api.chaoxing.com/work/task-list?courseId=&classId=&cpi=`（移动端 UA），正则解析 HTML（`client.js:120-135`；`parser.js:32-64`） | 有标题/状态/截止时间/剩余时间；**无题目、无答案** |
| 考试安排 | ❌ | — | 未实现 |
| 通知 | ❌ | — | — |
| 课程资料 | ❌ | — | — |
| 课表 | ❌ | — | — |
| 云盘 | ❌ | — | — |
| 消息/IM | ❌ | — | — |

## 关键接口（从代码提取，注明文件:行）

**对外自建 REST（`src/http/app.js`）**

| 用途 | 方法 | URL / 路径 | 关键参数 | 出处 |
|---|---|---|---|---|
| 健康检查 | GET | `/health` | 无需鉴权 | `app.js:35-38`、`:187-191` |
| 创建扫码会话 | POST | `/v1/sessions/qr` | 无 body；返回 `sessionId`、`uuid`、`qrPngBase64`、`qrImageDataUrl` | `app.js:40-64` |
| 查询会话登录态 | GET | `/v1/sessions/{sessionId}` | — | `app.js:81-86` |
| 删除本地会话 | DELETE | `/v1/sessions/{sessionId}` | — | `app.js:72-76` |
| 轮询扫码状态 | POST | `/v1/sessions/{sessionId}/qr/poll` | 返回 `waiting` / `scanned` / `confirmed` / `expired` / `error` | `app.js:88-110`；状态映射 `client.js:70-83` |
| 登出 | POST | `/v1/sessions/{sessionId}/logout` | 清空 chaoxing/mooc 域 Cookie | `app.js:112-117`；`client.js:156-160` |
| 课程列表 | GET | `/v1/sessions/{sessionId}/courses` | `includeArchived`（默认 true） | `app.js:119-132` |
| 作业列表 | GET | `/v1/sessions/{sessionId}/assignments` | `includeArchived`（true）、`includeSubmitted`（false）、`raw`（false） | `app.js:134-157` |

**上游学习通接口（`src/chaoxing/client.js`）**

| 用途 | 方法 | URL / 路径 | 关键参数 | 出处 |
|---|---|---|---|---|
| 登录页（拿初始 Cookie） | GET | `https://passport2.chaoxing.com/login` | — | `client.js:5`、`:31` |
| 申请二维码 | POST | `https://passport2.chaoxing.com/refreshQRCode` | 表单空 body；返回 `uuid`、`enc` | `client.js:33-43` |
| 二维码图片 | GET | `https://passport2.chaoxing.com/createqr?uuid={uuid}&fid=-1` | `uuid`、`fid=-1` | `client.js:45-48` |
| 轮询扫码 | POST | `https://passport2.chaoxing.com/getauthstatus/v2` | 表单 `uuid`、`enc`、`doubleFactorLogin=0`、`forbidotherlogin=0`；`type` 4=已扫、6/7=过期 | `client.js:51-84` |
| 补全登录态 | GET | `http://i.mooc.chaoxing.com/space/index` | 注意是 **http** | `client.js:87` |
| 会话校验 | GET | `https://sso.chaoxing.com/apis/login/userLogin4Uname.do` | 返回 `result:true` + `msg.name` 即已登录 | `client.js:7`、`:89-107` |
| 课程列表 | GET | `https://mooc1-api.chaoxing.com/mycourse/backclazzdata?view=json&mcode=&rss=1` | 移动端 UA + `X-Requested-With: com.chaoxing.mobile` | `client.js:6`、`:109-118` |
| 作业列表 | GET | `https://mooc1-api.chaoxing.com/work/task-list` | `courseId`、`classId`、`cpi` | `client.js:122-130` |
| 作业条目解析 | 正则 | 返回 HTML | 只要 `<li … onclick="goTask(this)">`；`data1`/`data` 属性 = 作业 ID；`<p>` 首段 = 标题；首个无 class 的 `<span>` = 状态；`span.fr` = 剩余时间 | `parser.js:32-64`、`:91-125` |

## 登录与会话

- 登录方式（账号密码 / 短信 / 扫码 / cookie 导入）：**扫码登录**（唯一方式）。流程：`POST /v1/sessions/qr` 取二维码 → 用户用学习通 App 扫码确认 → 调用方轮询 `/qr/poll` 直到 `confirmed`（`README.md` 核心流程、`client.js:30-98`）。不支持账号密码，也不支持外部 Cookie 导入。
- 是否 AES 加密、密钥：**无**。二维码流程不需要加密；`enc` 是服务端下发的二维码令牌，直接回传即可（`client.js:41-57`）。
- 会话持久化方式：`FileSessionStore` 把每个 `sessionId` 的 Cookie/登录态/二维码状态写成 JSON 文件，落在 `DATA_DIR`（默认 `./data`）下的 `sessions/<uuid>.json`（`src/storage/file-session-store.js:6-40`、`src/config.js:14`）。调用方只持有 `sessionId`，不接触 Cookie。
- 关键文件：`src/http/app.js`（路由与鉴权）、`src/chaoxing/client.js`（上游协议 + 手动跟随重定向）、`src/chaoxing/cookie-jar.js`（自写 CookieJar，202 行，含 `Set-Cookie` 解析与域匹配）、`src/chaoxing/parser.js`（正则解析 HTML）、`src/storage/file-session-store.js`。

## 架构与工程质量

- 目录结构：`src/index.js`（入口）→ `src/http/app.js`（纯 `node:http` 手写路由，无 Express）→ `src/chaoxing/{client,parser,cookie-jar,assignment-filter}.js` → `src/storage/file-session-store.js`。分层干净，`config.js` 集中环境变量。
- 依赖：**零运行时依赖**，只用 `node:http`、`node:fs/promises`、`node:crypto`、全局 `fetch`（`package.json` 无 dependencies）。这是本批最轻的部署成本。
- 测试：`node --test`，2 个文件 6 个用例（`test/parser.test.js` 4 个、`test/cookie-jar.test.js` 2 个），只覆盖 HTML 解析与 Cookie 解析；路由与登录流程无测试。
- 文档质量：**良好**。`README.md` 给完整 curl 示例与环境变量；`docs/openapi.yaml`（240 行）是真正的 OpenAPI 描述，8 个 path 全有 summary。README 还诚实标注「学习通作业列表相关逻辑是 Claude 写的」。
- 工程细节：`request()` 手写重定向跟随（最多 8 次，303 或 301/302+非 GET 时降级为 GET，`client.js:172-227`）；移动端请求带专用 UA 与 `X-Requested-With: com.chaoxing.mobile`（`client.js:181-185`）；`API_TOKEN` 可选的 Bearer 鉴权（`app.js:187-191`）；CORS 可配。

## 可复用性评估

**抓到的字段**
- 课程（`parser.js:19-28`）：`id`（courseId）、`name`、`teacherName`、`classId`、`cpi`、`isArchived`。
- 作业（`parser.js:51-60`）：`id`、`courseId`、`courseName`、`title`、`dueDate`（由「剩余 X 周/天/小时/分钟/秒」**推算**成绝对时间，`parser.js:66-81`）、`status`、`type`（固定 `'作业'`）、`remainingTime`（原文）。
- 对外过滤后（`assignment-filter.js:28-40`）：`id`（`{courseId}-{id}`）、`originalID`、`courseID`、`courseName`、`title`、`dueDate`（ISO）、`status`、`type`、`remainingTime`。
- **不抓**：题目、选项、答案、解析、得分、考试、通知、章节、资料。

**是否有字体加密 / 反爬**
- **无字体加密**——不读题目文本，`font-cxsecret` 与它无关。
- 有轻度反爬适配：移动端 UA、`X-Requested-With`、`Accept-Language: zh_CN`（`client.js:181-185`），以及串行/限流（`requestConcurrency` 默认 6，`mapLimit` 实现，`client.js:254-268`）。
- 没有验证码处理，也没有重试；`requireLoggedIn()` 每次业务请求前都先打一次 SSO 校验（`client.js:162-170`），Cookie 失效时返回 401 `NOT_LOGGED_IN`。

**能不能拿来当「学习通题目信息获取接口层」**
- **不能**，它没有任何题目能力，`/assignments` 返回的只有元数据。
- 但它是本批**唯一一个「真正把学习通会话做成可复用服务」**的项目：扫码登录 + Cookie 服务端托管 + `sessionId` 抽象 + OpenAPI 契约。如果最终要做「题目信息获取接口层」，这个项目的**会话管理与服务骨架**是最值得抄的部分（`cookie-jar.js` + `file-session-store.js` + `app.js` 的鉴权/CORS），把 `/assignments` 换成「作业详情/题目」接口即可。
- 注意它的作业列表走的是**移动端 `work/task-list`**，与 `homework-checker` 的 Web 端 `mooc2/work/list` 是两条不同路径，可互为备份。

**优点**
- 零依赖 + MIT + OpenAPI 文档，是 6 个里**最容易嵌进其他系统**的一个。
- 会话抽象正确：调用方只拿 `sessionId`，Cookie 不落地到调用方，`FileSessionStore` 带 `assertSessionId` 校验（`file-session-store.js`）。
- 自写 `CookieJar`（202 行）处理 `Set-Cookie` 多值、`SameSite`、`hostOnly`、路径匹配，比直接塞 Cookie 头稳。
- `raw=true` 开关让调用方可以绕过「未完成 + 未过期」过滤拿原始结果（`app.js:141-143`），设计上考虑了调试与二次加工。

**局限 / 坑**
- **与题目需求不匹配**：只到作业元数据层。
- 课程列表解析要求 `channel.cataid === '100000002'`（`parser.js:8`），且 `classId` 取 `channel.key`（`:14`）——与 `homework-checker` 取 `content.id` 的做法冲突，**至少有一方对当前线上字段的假设是过时的，未验证**。
- `dueDate` 是**推算值**（当前时间 + 剩余时长），不是平台给的绝对截止时间；每次请求结果都会漂移，不适合做持久化存储（`parser.js:66-81`）。
- 作业 HTML 用正则解析（`<li>` 配对、`onclick="goTask(this)"` 精确匹配），比 DOM 解析脆弱；只认 `goTask` 这一种条目。
- 无重试、无验证码处理、无并发上限外的限流；`fetchAllAssignments` 对单课程失败直接 `.catch(() => [])` 吞掉（`client.js:139-141`），会**静默丢课程**。
- 0 star、单作者、2026-05 后无更新；`i.mooc.chaoxing.com/space/index` 还是 http。
- 无考试、无通知、无章节。

## 结论

**「学习通会话服务化」的最佳骨架，但不是题目接口层。** 它把扫码登录、Cookie 托管、课程与作业列表封装成了零依赖、带 OpenAPI 的 REST 服务，MIT 许可、易集成；但数据只到「作业标题/状态/截止时间」，一行题目解析都没有。若要做只读的题目获取服务，建议以本项目的 `session` + `cookie-jar` + `app` 骨架为底，把上游的 `/assignments` 替换成「作业详情页 → 题目提取」（解析侧可复用 `chenhuilin2/chaoxing-work-export` 的提取器）。
