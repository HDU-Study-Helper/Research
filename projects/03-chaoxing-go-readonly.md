# DeliciousBuding/chaoxing

| 项 | 内容 |
|---|---|
| 仓库地址 | https://github.com/DeliciousBuding/chaoxing |
| Star | 0（2026-10 抓取） |
| 主语言 | Go（go.mod 要求 1.26.9） |
| License | Apache-2.0 |
| 最近提交 | 2026-10-18 |
| 项目类型 | 只读信息获取（自托管服务：HTTP MCP + CLI + OAuth 网关） |
| 与「信息获取」需求契合度 | ★★★★☆ |
| 代码规模 | 67 文件 / 8221 行 Go（含测试；`internal/upstream/data.go` 1057、`access/server.go` 751、`operation/registry.go` 389、`upstream/client.go` 384、`chapters.go` 289、`mcphttp/server.go` 277） |

## 一句话定位

把「只读」当成**契约**而不是口号来做的自托管学习通信息网关：13 个 operation 由单一注册表（`internal/operation/registry.go`）同时驱动 CLI、本地 daemon 和 HTTP MCP，每个结果强制带 `meta.status/coverage/freshness/warnings` 覆盖率元数据，上游访问走「域名白名单 + 路径黑名单 + 只读注解 + 每账号串行队列」四重约束；OAuth（`chaoxing.read`）只保护 MCP 端点，账号凭据 AES-GCM 落盘。

## 覆盖的信息域

| 业务域 | 支持 | 实现方式（接口/页面解析） | 备注 |
|---|---|---|---|
| 课程列表 | ✅ | GET `mooc1-api.chaoxing.com/mycourse/backclazzdata?view=json&rss=1`，JSON 解析 `channelList[].content.course.data[]`（data.go:120-165） | `list_courses` 是少数几个 `complete:true` 的操作；不推断当前学期 |
| 章节与任务点 | 部分 | 课程中间页取 `enc/openc` 签名 → GET `mycourse/studentcourse`，解析 `chapter_item`/`catalog_sbar`/`icon_yiwanc`/`catalog_points_yi`（chapters.go:38-95, 209-289） | 只给**章节摘要 + 显式任务点数**，不枚举 task card；`task_points` 在 `unsupported_domains` 里（registry.go:388） |
| 作业列表/详情 | ✅ | 全局 feed GET `mooc1-api.chaoxing.com/work/stu-work`（data.go:255-283）；带课程选择器时逐班签名扫描 GET `mooc1.chaoxing.com/mooc-ans/mooc2/work/list`（data.go:371-457）；详情读列表行的 `DetailURL`（data.go:461-540） | 状态映射保守：只有「未交/未提交」算 pending，「已交/已提交/已批阅」算 submitted，其余 unknown；`已截止` 只影响 availability |
| 考试安排 | 部分 | GET `mooc1-api.chaoxing.com/exam-ans/exam/test/examcode/examlist`，按 `<tr class="dataTr">` 解析，**只在表头能对上时才映射字段**（data.go:552-606） | 永远 `complete:false`，`coverage: "exam_list_page_only..."`；未映射列保留 raw |
| 通知 | ✅ | POST `notice.chaoxing.com/pc/notice/getNoticeList`，固定 `type=0, notice_type=0, sort=0` + `lastValue` 游标（data.go:744-762） | 只读列表，**不跟详情、不标已读**；`complete` 永远 false；`include_raw` 默认 false 以减少隐私字段 |
| 课程资料 | 部分 | GET `mooc2-ans.chaoxing.com/mooc2-ans/coursedata/stu-datalist`，只返回 `text`（整页纯文本，data.go:1021-1049） | **无文件夹遍历、无下载**；`folder_id` 参数显式返回 `UNSUPPORTED`（1036-1038） |
| 课表 | ✅ | POST `kb.chaoxing.com/pc/curriculum/getMyLessons`，`week` 1..30 默认 1（data.go:1003-1020） | 原样返回上游 JSON 放 `data`，不做周次合并；文档明确「completeness is not established」 |
| 云盘 | ❌ | 无 | — |
| 消息/IM | ❌ | 无 | `group_messages`、`inbox` 在 `unsupported_domains` 里（registry.go:388） |

## 关键接口（从代码提取，注明文件:行）

### 13 个 operation 目录（`internal/operation/registry.go:54-68`）

| Operation ID | MCP 工具名 | 参数（schema 由 registry 生成） | 上游来源 | 出处 |
|---|---|---|---|---|
| `connection.status` | `get_connection_status` | 无 | 强制一次全新课程读取以验证会话 | registry.go:55；data.go 无独立函数，走 `Call` 分支 client.go:331-343 |
| `courses.list` | `list_courses` | 无 | `mycourse/backclazzdata` | registry.go:56 |
| `assignments.list` | `list_assignments` | `course`、`course_id`、`class_id`、`status`(all/pending/submitted/unknown)、`limit`(1..100)、`offset`(0..100000) | 全局 feed 或逐班签名扫描 | registry.go:57, 39 |
| `assignments.get` | `get_assignment` | `id`（必填，`course:class:work`） | 列表行的详情 URL | registry.go:58 |
| `exams.list` | `list_exams` | 无 | `examcode/examlist` | registry.go:59 |
| `notices.list` | `list_notices` | `limit`(1..100)、`cursor`、`include_raw`(bool) | `notice/getNoticeList` | registry.go:60 |
| `schedule.get` | `get_schedule` | `week`(1..30) | `getMyLessons` | registry.go:61 |
| `materials.list` | `list_materials` | `course_id`、`class_id`、`cpi`（三者必填） | `stu-datalist` | registry.go:62 |
| `study.overview` | `get_study_overview` | `course`、`course_id`、`class_id`、`limit` | 作业聚合 | registry.go:63 |
| `study.actions` | `list_action_items` | 同上（无 status/offset） | 作业聚合，仅 pending/unknown | registry.go:64 |
| `study.digest` | `get_study_digest` | 上述 + `notice_limit`(1..20)、`exam_limit`(1..20) | 作业+考试+通知合成 | registry.go:65 |
| `capabilities.list` | `get_capabilities` | 无 | 本地注册表，不打上游 | registry.go:66 |
| `chapters.list` | `list_chapters` | `course_id`、`class_id`、`cpi`（必填）+ `limit`/`offset` | 中间页 + `studentcourse` | registry.go:67 |

### 上游端点与参数

| 用途 | 方法 | URL / 路径 | 关键参数 | 出处 |
|---|---|---|---|---|
| 登录 | POST | `https://passport2.chaoxing.com/fanyalogin` | `fid=-1`、`uname`=AES(手机号)、`password`=AES(密码)、`refer=https%3A%2F%2Fi.chaoxing.com`、`t=true`、`forbidotherlogin=0`、`validate=""`、`doubleFactorLogin=0`、`independentId=0` | client.go:260-261 |
| 课程列表 | GET | `https://mooc1-api.chaoxing.com/mycourse/backclazzdata` | `view=json`、`rss=1` | data.go:26, 124 |
| 全局作业 feed | GET | `https://mooc1-api.chaoxing.com/work/stu-work` | 无 | data.go:259 |
| 课程中间页（取签名） | GET | `https://mooc1.chaoxing.com/visit/stucoursemiddle` | `courseid`、`clazzid`、`cpi`、`ismooc2=1`、`v=2` | data.go:375-376 |
| 作业列表（签名扫描） | GET | `https://mooc1.chaoxing.com/mooc-ans/mooc2/work/list` | `courseId`、`classId`、`cpi`、`ut=s`、`enc=<workEnc>`、`stuenc=<页面 enc>`、`openc`、`t=<ms>`、`isdisplaytable=2`、`pageNum=<1..20>` | data.go:393, 402-403 |
| 作业详情 | GET | 列表行 `data` 属性原样（`safeURL` 校验后） | 复用行内 URL，不自行拼签名 | data.go:508 |
| 考试列表 | GET | `https://mooc1-api.chaoxing.com/exam-ans/exam/test/examcode/examlist` | 无 | data.go:601 |
| 通知列表 | POST | `https://notice.chaoxing.com/pc/notice/getNoticeList` | `type=0`、`notice_type=0`、`lastValue=<cursor>`、`sort=0` | data.go:757 |
| 课表 | POST | `https://kb.chaoxing.com/pc/curriculum/getMyLessons` | `week=<1..30>` | data.go:1011 |
| 课程资料 | GET | `https://mooc2-ans.chaoxing.com/mooc2-ans/coursedata/stu-datalist` | `courseid`、`clazzid`、`cpi`、`ut=s` | data.go:1039-1040 |
| 章节目录 | GET | `https://mooc2-ans.chaoxing.com/mooc2-ans/mycourse/studentcourse` | `courseid`、`clazzid`、`cpi`、`enc`、`openc`、`fromMiddle=1`、`ut=s`、`t=<ms>` | chapters.go:83-84 |

### 只读约束（这是本项目最值得抄的部分）

- `safeURL`（client.go:150-163）：只允许 `https`、无 userinfo、端口为空或 443、主机名等于 `chaoxing.com` 或以 `.chaoxing.com` 结尾；再叠加路径黑名单 `studentstudyajax`、`/knowledge/cards`、`/log/setlog`、`/ananas/job/`、`/multimedia/log/`、`/savetimepc`、`/mooc-ans/api/work`、`/markread`、`/setread`——注释写明「GET 不等于只读」。
- 章节读取单独一套 `chapterGET`（chapters.go:128-190）：允许跟随重定向但每跳都过 `safeURL`，且用固定 endpoint label 打日志，不泄露原始 URL/签名。
- MCP 工具注解（mcphttp/server.go:52-56）：`readOnlyHint:true`、`destructiveHint:false`、`idempotentHint:true`、`openWorldHint:false`，`securitySchemes` 为 `oauth2` + `chaoxing.read`。
- 结果契约（registry.go:309-380）：`meta.status` 只有 `complete`/`partial`；`coverage.complete` 独立于分页；未识别的提交状态永不算 submitted（data.go:43-60）。

## 登录与会话

- 登录方式（账号密码 / 短信 / 扫码 / cookie 导入）：**仅账号密码**，凭据由 `chaoxing configure` 初始化后以 AES-GCM 密封保存（`internal/vault`，vault.go:1-60，32 字节独立密钥文件，原子写 0600）。会话失效时 `authenticatedRead` 自动重登并**重试一次**（client.go:283-301），失败进入 `AUTH_COOLDOWN` 一分钟冷却（252-255）。
- 是否 AES 加密、密钥：**是**。`EncryptLogin` 手工实现 AES-128-CBC + PKCS7 + base64，key=iv=`u2oh6Vu^HWe4_AES`（client.go:164-172）。**与前三项不同的是**：登录用的对称密钥只用于上游握手；本地凭据/会话用 AES-GCM 分别加密（`vault.SealData`/`OpenData`）。
- 会话持久化方式：cookie 按「URL（去 query、路径归一为 /）」快照，每次响应都合并写回 `SessionPath`（client.go:173-203）；`saved` map 保留各站点 cookie 以便重启恢复（135-147）。OAuth 侧另有 `oauth-refresh.key` 签 refresh proof。
- 关键文件：`internal/upstream/{client,data,chapters}.go`（上游）、`internal/operation/registry.go`（契约）、`internal/vault/vault.go`（加密）、`internal/access/server.go`（OAuth）、`internal/mcphttp/server.go`（MCP 适配）、`internal/admission/gate.go`（并发闸门）、`docs/tools.md`（127 行工具契约）。

## 架构与工程质量

- 目录结构：`cmd/chaoxing`（`serve`/`call`/`query`/`configure`/`version`）+ `internal/{operation,upstream,vault,access,mcphttp,admission,egress,statestore}`。AGENTS.md 规定了分层边界：协议解析只进 `upstream`，契约只进 `operation`，CLI/daemon/MCP 必须共享同一注册表。
- 依赖：极少——`golang.org/x/net`（HTML 解析）+ 间接依赖 `modernc.org/sqlite`（仅可选 egress 健康存储）。无 Web 框架。
- 测试：**95 个 `func Test`**，覆盖 tenant 隔离、注册重试、释放安全、并发预算、覆盖率、chapters 解析、daemon 响应、路径别名拒绝；`.github/workflows/ci.yml` + `release.yml`（Linux arm64/amd64、Windows amd64 + SHA256SUMS）。测试密度是本批次最高。
- 文档质量：**极强**。`docs/tools.md` 逐 operation 写清参数、覆盖语义、游标协议（`lastPage` 是终止标志而非页码、`page:` 前缀游标）、错误码语义（`UPSTREAM_SCHEMA` 不等于空列表）；`docs/architecture.md` 给了并发预算表（账号 1/8、出站 4/32、MCP 传输 4/0）与 SQLite 耐久性取舍；`docs/configuration.md` 给了 Cloudflare Tunnel + 双 loopback 端口（8792 公开 / 8793 私有）的部署范式；另有 `SECURITY.md`、`CONTRIBUTING.md`、`AGENTS.md`、`CHANGELOG.md`（v0.3.2 逐条）。

## 可复用性评估

**优点**

- **只读是结构性强制的，不靠自觉**：域名白名单 + 路径黑名单 + 响应大小上限（4 MiB，client.go:229-235）+ 重定向每跳过 `safeURL` + 工具级 `readOnlyHint`。想加写操作必须改 `safeURL`，成本很高——这正是本项目要的定位。
- **覆盖率元数据是稀缺资产**：`meta.coverage.complete/scope`、`coverage_details.classes`、`sources_failed`、`warnings` 让下游能区分「确实没有作业」和「只扫到一部分」。文档反复强调「空 feed 不等于没有作业」，这个语义对信息层很关键。
- 工程化最完整：单一 operation 注册表驱动三端、OAuth（PKCE S256 + 60s code + 15min token + 30 天 refresh family + DCR/CIMD）、多租户 `/t/<id>/`、SOCKS5 出站池、限流与预算、95 个测试、CI/Release。
- 有可直接借用的协议修正：`chapters.go:35-36` 明确标注「Protocol reference: DanMo661/Xuexitong-mcp client.py, revision ebce2cc…（fetch_chapters）」，说明作者已对照 01 号项目做过实测校准（v0.2.1 changelog 记录「上一版拒绝所有重定向导致章节读失败」的修复）。
- 保守的状态映射（data.go:43-60）可以直接抄：`已截止` 只改 availability，不改 submission。

**局限 / 坑**

- **资料域太弱**：`materials.list` 只返回整页纯文本，不能下钻文件夹、不能下载文件（`folder_id` 显式 `UNSUPPORTED`）。对本项目「课程资料」需求只是「看得到名字」，拿不到文件。
- **无云盘、无消息/IM、无 task point 明细、无成绩**，`unsupported_domains` 已诚实列出 7 项。
- **部署重**：要 `configure` 生成密封凭据 + OAuth owner 密码哈希 + 两个 loopback 端口 + 反向隧道，且 `serve` 必须常驻。相比 01 号项目的「`python -m` 起进程」，接入成本高一个量级。
- **作业覆盖依赖上游分页一致性**：`complete:true` 要求每班扫描行数与上游总数吻合（data.go:398-456，最多 20 页 / 1000 行），任一班级失败整请求降级为 partial。全局 feed 永远 `complete:false`。
- **课程列表接口与 01 号不同**：走 `backclazzdata` JSON（data.go:124）而不是 `courselistdata` HTML，两条路径都存在，迁移时要注意语义差异（`retired` 标记、不选当前学期）。
- 星数 0、无外部用户验证；README 自述「未使用真实账号以外的方式验收」，实际可用性完全取决于作者自测。
- 面向「AI 助手读」而优化：结果字段多、嵌套深（`meta`+`coverage_details`+`upstream_pagination`），做业务后端时要再剥一层。

## 结论

**能当信息获取接口层用，但要用它的「骨架」而不是「成品」。** 如果本项目要的是**长期可维护、可审计、多账号**的只读信息层，这是本批次最好的架构参考：`operation` 注册表 + `SafeFault` + 覆盖率元数据 + `safeURL` 白名单这三件套值得整体移植；13 个 operation 已覆盖课程/作业/考试/通知/课表/章节 6 个域，且每个都有明确的 partial 语义。

缺口：① 资料只能列文本、不能下载（必须自己补 `downloadData` + `pan-yz` Referer，01 号项目已有现成实现）；② 消息/IM、云盘、任务点明细完全没有；③ 部署与 OAuth 复杂度对「只想取数」的场景是负担——可以只取 `internal/upstream` + `internal/operation`，丢掉 `access`/`mcphttp`，用 3 个包换一个干净的只读客户端。
