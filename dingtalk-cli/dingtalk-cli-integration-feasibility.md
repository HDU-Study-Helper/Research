# 钉钉 Workspace CLI（dws）源码分析与「集成进自定义应用、脱离官方二进制」可行性评估

> 分析对象：`dingtalk-workspace-cli`（GitHub `DingTalk-Real-AI/dingtalk-workspace-cli`，本地 `v1.0.65` / commit `115ff55a`，2026-10-20）
> 分析方式：源码通读 + 本机构建 + 运行时探测（未登录态）
> 结论口径：区分「已验证（构建/运行实测）」「源码证据」「待实测未知」三类

---

## 0. 结论摘要（TL;DR）

**一句话：技术上可行，但不是「自由了」，而是把依赖从「官方二进制」转移到了「钉钉服务端 + 应用准入」上。**

| 判断项 | 结论 | 依据 |
|---|---|---|
| 源码能否自编译 | ✅ 可以（实测 53s 出 50MB 二进制） | 见 §5.1 |
| 是否存在二进制验签 / 授权码 / 反调试 | ❌ 不存在，运行期无任何完整性校验 | §3.1 |
| 是否绑死官方 ClientID | ❌ 不绑死；官方 ClientID 甚至可匿名获取 | §3.2 |
| 业务逻辑是否在客户端 | ❌ 基本不在；绝大多数工具是服务端 MCP 透传（仅 schema/audit/aicard/plugin 等少量本地工具） | §2.3 |
| 能否换成自有钉钉应用凭证 | ✅ 官方支持（`DWS_CLIENT_ID` / `--client-id` / app config） | §3.3 |
| 网关是否接受自有应用 token | ❓ **最大未知**，必须实测 | §7.1 |
| 组织是否放行（CLI 准入开关） | ❌ 由钉钉侧控制（org 开关 + 用户范围 + 渠道范围） | §3.4 |
| 专有二进制载荷能否随产品再分发 | ❌ 明确禁止（NOTICE 声明） | §4.1 |
| 源码许可证 | ✅ Apache-2.0 | §4.1 |
| 第三方组件许可证 | ⚠️ SafeChat / AEM SDK 无明确授权文本 | §4.2 |

**可行性评级（满分 10，针对「放进自己的 App、不再分发官方二进制」这个目标）：**

| 路线 | 评级 | 说明 |
|---|---|---|
| A. 自编译 dws + 子进程调用 | **8/10** | 一周级落地，风险主要在服务端准入 |
| B. Fork + edition overlay 白标定制 | **6/10** | 官方预留了嵌入钩子，但要背内部包耦合与高频上游 |
| C. 协议级自研瘦客户端（真脱离） | **4/10** | 协议简单，但 1501 个工具的语义/兜底要自己补 |
| D. 弃用 MCP，改自有应用 + OpenAPI | **7/10** | 最合规最自主，但拿不到 dws 的现成能力目录 |

> 推荐组合：**A 起步 → 需要白标/裁剪时转 B → 只把 10~20 个高频能力搬到自有技术栈时才做 C**；D 作为合规兜底与降级通道。

---

## 1. 源码速览

### 1.1 规模与构成

| 指标 | 数值 |
|---|---|
| 语言 | Go（`go 1.26.7`） |
| Go 文件 | 2,444 个，其中测试 1,429 个 |
| 代码行数（internal/pkg/cmd） | ≈ 80 万行（含测试） |
| 顶层包 | `cmd/`（入口）、`internal/`（56 个子包）、`pkg/`（14 个公开包）、`third_party/`（4 个） |
| 命令面 | 32 个产品 / 1,501 个工具（`dws schema list` 实测；含 `dev/doc/sheet` 等工具类产品，`--help` 只展示 24 个有静态端点的服务） |
| 发布节奏 | 140 个 tag、119 条 CHANGELOG，2026-10 单月 5~44 commit/天 |
| 仓库体积 | `.git` 198 MB（含 14 MB 运行时载荷、36 MB SafeChat 静态库） |

### 1.2 进程结构与执行链

```text
cmd/main.go
 ├─ RunSchemaCacheBuilder(隐藏子进程入口，用于装配 Schema 缓存)
 ├─ telemetry.RunWorker(隐藏子进程入口，遥测发送)
 └─ app.ExecuteWithTelemetry()
      ├─ 读取 Agent 元数据快照 / 安装信号处理 / 初始化输出 ResultStore
      ├─ newPipelineEngine() → cobra 命令树（app.NewRootCommand）
      ├─ pipeline.RunPreParse()（argv 纠错：--userId → --user-id、--limit100 → --limit 100）
      ├─ root.ExecuteC()
      │    ├─ PersistentPreRunE：插件加载、凭证/Profile 解析、审计 Sink、日志
      │    └─ RunE → corecmd / shortcut.RuntimeContext
      │         └─ helpers.CallMCPTool*OnServerContext()
      │              └─ internal/transport.Client（JSON-RPC over HTTPS）
      │                   └─ https://mcp-gw.dingtalk.com/server/<hash>
      └─ 统一结果发射（internal/output）→ stdout
```

关键点：**CLI 本身是一个「带强类型契约与安全护栏的 MCP 客户端」**，不是业务实现。

### 1.3 与官方二进制的耦合面（先给结论表）

| 耦合面 | 是否绑定官方二进制 | 证据 | 影响 |
|---|---|---|---|
| 二进制完整性/签名 | **否** | 全仓库无运行时验签；`cmd/binary-sign-tool` 仅用于 OpenHarmony 打包 | 自编译二进制与官方二进制对服务端不可区分 |
| OAuth ClientID | **弱** | 内置值为占位符 `<YOUR_CLIENT_ID>`（`internal/auth/endpoints.go:67`） | 官方 ID 从 MCP 公开接口获取（§3.2） |
| ClientSecret | **是（托管模式下）** | 托管模式 secret 只在服务端，换票走 `/oauth2/getToken` | 自编译可复用该模式，但等于蹭官方应用 |
| 服务端准入 | **是** | `/cli/cliAuthEnabled` 组织开关、用户/渠道白名单 | 自建应用也要过这道闸 |
| 本地状态 | 否 | `~/.dws`，可被 `DWS_CONFIG_DIR` 重定向 | 可完全隔离到 App 私有目录 |
| 原生载荷 | **是（部分能力）** | `third_party/runtimepayload` + `x-dingtalk-ext` 头 | 缺失时降级，不阻断登录/业务（官方文档口径） |
| IM 消息加解密 | **是（CGO 时）** | SafeChat 静态库，`CGO_ENABLED=0` 自动切 stub | 纯 Go 构建会禁用加密消息能力 |
| 遥测 | 否 | `DO_NOT_TRACK` 一键关闭 | 可关 |
| 自动升级 | 否 | `dws upgrade` 拉 GitHub/npm 官方发行版 | **会覆盖自编译二进制**，必须禁用 |

---

## 2. 架构拆解：能力到底在哪一侧

### 2.1 命令声明与机器契约

- 每个叶子命令声明 `Flags / Constraints / Safety / Contract / ProductDecl`，运行时装配成 Schema（`ResolveSchemaBuild`，`internal/cli`），并通过 `dws schema` 暴露给 Agent。
- `Safety` 四元组是集成时最有价值的元数据：`effect=read|write|destructive`、`risk=low|medium|high`、`confirmation=not_required|user_required`、`idempotency`。
- 实测一个叶子契约（`dws schema --cli-path "todo task create" --compact -f json`）：

```json
{
  "canonical_path": "todo.create_personal_todo",
  "cli_path": "todo task create",
  "effect": "write",
  "confirmation": "not_required",
  "idempotency": "unknown",
  "interface_mode": "mcp",
  "parameters": {
    "executors": { "type": "string", "required": true, "description": "执行者 userId 列表；逗号分隔…" },
    "due":       { "type": "string", "format": "date-time", "required": false }
  },
  "examples": ["dws todo task create --title \"修复线上Bug\" --executors <USER_ID_1>,<USER_ID_2> --priority 40"]
}
```

> 这意味着一件事：**你可以不写任何钉钉业务代码，直接把 `dws schema` 转成自家 Agent 框架的 tool 定义**（§6.4）。

### 2.2 执行器与传输

- `internal/executor` 负责 invocation 路由；`internal/transport` 是标准 MCP Streamable-HTTP 客户端：
  - `initialize`（支持 `2025-03-26 / 2024-11-05 / 2024-06-18` 三个协议版本，`client.go:592`）
  - `notifications/initialized`、`tools/list`（含分页）、`tools/call`（`client.go:636-711`）
  - Bearer 认证（`client.go:878`），域名白名单（`DWS_TRUSTED_DOMAINS`，默认 `*.dingtalk.com,*.dingtalk.io`）
- 业务命令大多是一次 MCP 透传（`internal/shortcut/runner.go:131-180`）：`CallMCP(tool, params)`。
- 少数「smart shortcut」做多步编排（先 `contact` 解析人名，再 `chat` 发送），编排逻辑在 CLI，但每次调用仍是服务端工具。

### 2.3 静态端点目录

- `internal/syncdata/endpoints.go` 是生成文件（`Code generated by cmd/sync-oss. DO NOT EDIT.`，来源标注 `wukong.StaticServers()`），把 27 个产品映射到 `https://mcp-gw.dingtalk.com/server/<hash>`；`pkg/edition/default.go` 另补 5 个「对外不展示但可显式调用」的服务（mcp-meta / whiteboard / contract / drive-internal / dingtalk-file）。
- 端点 hash 是钉钉侧服务标识，**不是密钥**；请求仍需用户 token。
- 我实测直接 POST 该端点（无 token）返回：

```http
HTTP/2 400
{"error":"Missing service_id or access_key"}
```

即：网关按 token 解析 `service_id/access_key`，**协议是纯 token 认证，没有客户端身份证明**。

### 2.4 本地状态与安全模型

| 项 | 实现 | 集成含义 |
|---|---|---|
| 配置目录 | `DWS_CONFIG_DIR` > `~/.dws` | 可指到 App 私有目录，天然多实例隔离 |
| Token 存储 | PBKDF2-SHA256(600k) + AES-256-GCM，密钥由**网卡 MAC** 派生（`internal/security/fingerprint.go`、`crypto.go`） | 换机/克隆 VM 无法解密；容器内 MAC 变化会失效 |
| Keychain | macOS Keychain / Windows DPAPI / Linux file-DEK | 可被 overlay 的 `SaveToken/LoadToken` 替换 |
| Profile | 多组织槽位，`--profile corpId:userId` 选择 | 多租户场景可直接复用 |
| 审计 | 本地 JSONL + 可选转发（`internal/audit`；`DWS_AUDIT=0` 关闭，`DWS_AUDIT_FORWARD_URL` 转发 SIEM） | 企业合规可读，可关可转 |
| 日志 | `$DWS_CONFIG_DIR/logs/dws.log` | 参数已脱敏 |

---

## 3. 与官方体系的真实耦合点（重点）

### 3.1 没有二进制级防伪（✅ 已验证）

- 全仓库检索 `signature/verify/codesign`：只有 OpenHarmony 打包签名工具（`internal/openharmony/sign/*`、`cmd/binary-sign-tool`）与业务字段（OSS 签名 URL）相关，**没有任何启动时校验自身签名、license 文件、机器指纹上报的代码**。
- 结论：服务端无法区分「官方 dws」与「你自己编译的 dws」。这既是可行性来源，也是合规风险来源。

### 3.2 官方应用身份是公开的（✅ 已实测）

`internal/auth/oauth_provider.go:254-259`：未配置自有应用时，登录会向 MCP 拉取官方 ClientID：

```go
mcpClientID, mcpErr := oauthFetchClientIDForLoginRegion(ctx, p.LoginRegion)
```

对应请求（`internal/auth/oauth_helpers.go:1836-1858`）是**无鉴权 GET**：

```text
GET https://mcp.dingtalk.com/cli/clientId
→ 200 {"result":"dingmbw5n9ktkkbbjv3g","success":true}   # 2026-10-20 实测
```

- 托管模式下 secret 不落地：授权码换票走 `POST https://mcp.dingtalk.com/oauth2/getToken`（`oauth_helpers.go:161`），服务端持密钥。
- **含义**：任何自编译二进制都能以「官方应用」身份登录，不需要官方二进制。但这属于搭便车，服务端一改策略就会失效，且大概率违反开放平台条款，**不建议作为产品基础**。

### 3.3 官方明确支持「自有应用」（✅ 已验证）

三条互斥的凭证来源，同源成对、不混用（`internal/auth/app_credentials.go:44-70`）：

```text
--client-id/--client-secret  >  DWS_CLIENT_ID/DWS_CLIENT_SECRET  >  app.json(+Keychain)
```

- 直接模式换票：`POST https://api.dingtalk.com/v1.0/oauth2/userAccessToken`，body `{clientId, clientSecret, code, grantType}`（`oauth_helpers.go:44-58`）。
- 应用级 token（给 `dws api` 用）：`POST https://api.dingtalk.com/v1.0/oauth2/accessToken`。
- `dws api` 的帮助文本把边界写得很清楚：**「通过 MCP 默认凭证登录获取的加密 token 不支持 raw API 调用」**（`internal/app/api_command.go:81`）。也就是说，官方应用身份与自有应用身份是两套世界。

### 3.4 服务端准入闸门（❌ 不可控，必须谈）

登录成功后（浏览器回环与设备流两条路径）都会调用：

```text
GET https://mcp.dingtalk.com/cli/cliAuthEnabled
Headers: x-user-access-token: <token>
         x-dws-channel: <DWS_CHANNEL>   # 可选，渠道码
```

返回并判定（`internal/auth/oauth_helpers.go:1456-1516`）：

| 字段 | 取值 | 语义 |
|---|---|---|
| `cliAuthEnabled` | bool | 组织是否开启 CLI 能力（org 开关 + userScope + channelScope 综合结果） |
| `userScope` | `all` / `specified` / `forbidden` | 全员 / 白名单 / 全员禁止 |
| `allowedUsers` | staffId[] | 白名单 |
| `channelScope` | `all` / `specified` | 渠道（发行方）维度限制，配合 `DWS_CHANNEL` |
| `channelConfigEnabled` / `hasDwsApply` | bool | 是否配置了渠道限制 / 用户是否已提交申请 |

被拒时的机器可读原因：`user_forbidden`、`channel_required`、`channel_not_allowed`、`user_not_allowed`、`cli_not_enabled`、`enterprise_not_authorized`。CLI 随后可查超管（`/cli/superAdmin`）并代发申请（`/cli/sendCliAuthApply`）。

**这是整个可行性判断的关键：能力不是「有没有二进制」，而是「组织是否放行、以什么渠道身份放行」。** `channelCode` 的存在说明钉钉有官方的「发行渠道」合作模型（README 提到 `DWS_CHANNEL=Qoderwork` 这类），这是比 fork 更正当的路径。

### 3.5 写入还有第二道闸：PAT（行为授权）

- `internal/pat`：写操作会触发「行为授权」，以 `x-dingtalk-dws-agent-code` + 实例 ID 作为授权键，用户在授权页确认后按 agent/channel 粒度放行。
- 集成含义：**写能力（发消息、建待办、改文档）不只看 token，还看宿主身份与用户逐次授权**；这层在自研客户端里必须自己实现协议，否则只能做只读。

### 3.6 版本检查与升级（可关，但默认会「回官方」）

- 版本检查只发生在 `version / auth status / 未知命令`，且 `DWS_NO_UPDATE_CHECK` 或 `edition.IsEmbedded=true` 可关（`internal/app/version_check.go:37`）。
- `dws upgrade` 默认拉 `DingTalk-Real-AI/dingtalk-workspace-cli` 的 GitHub Release 或 npm 包 `dingtalk-workspace-cli`（`internal/upgrade/github.go:54-55`、`registry.go:26-27`），会**原子替换当前二进制**。
- fork/自编译时必须在 overlay 里设 `IsEmbedded=true`（此时 upgrade 直接报错「请通过宿主完成升级」，`internal/app/upgrade.go:124`），或移除该命令。

---

## 4. 许可证与供应链

### 4.1 主许可证：Apache-2.0（✅）

`LICENSE` 为标准 Apache-2.0（Copyright 2026 Alibaba Group），无附加限制条款；含商标条款（第 6 条，不得用 DingTalk 商标暗示背书）。fork、修改、闭源分发、商用均被允许（需保留 NOTICE）。

### 4.2 三个例外（⚠️/❌）

| 组件 | 体积 | 许可状态 | 建议 |
|---|---|---|---|
| `third_party/runtimepayload/20260909`（5 平台原生库；构建时按平台以固定槽位 `go:embed` 进二进制，运行时释放到 exe 同级目录或缓存） | third_party 14 MB；单平台嵌入 1~4 MiB | NOTICE 原文：*"distributed only as part of supported DWS builds and must not be modified independently of its integrity manifest"*，且 *"remains subject to the rights granted by their provider"* | **不要随自研产品再分发**；需用空槽位替换 `internal/runtimepayload/assets/*.payload`（改代码，不是开关）；删除后 `x-dingtalk-ext` 头缺失，业务降级但不阻断（官方文档口径） |
| `third_party/safechat-go-sdk`（`lib/*/libsafechat.a`，OpenSSL 静态链接） | 36 MB | 仓库内无 LICENSE，NOTICE 仅声明 OpenSSL 许可，*"archives provided by the SafeChat SDK vendor"* | 用 `CGO_ENABLED=0` 构建即自动切 stub（`internal/msgcrypto/cipher_stub.go`），代价是加密消息收发不可用 |
| `third_party/aem-go-sdk`（`clitrack` 遥测） | 180 KB | README 明说：*"The upstream v0.4.0 source tree did not contain a LICENSE… Redistribution authorization is managed by the repository owners."* | fork 时**移除** `internal/clitelemetry` 与遥测入口，彻底消除该依赖 |

> 也就是说：**源码 Apache-2.0 ≠ 整个仓库可自由再分发**。真正干净的「自研产品」应构建一个「去载荷、去 SafeChat、去 AEM」的构建变体（构建命令见 §9.3）。

### 4.3 平台条款（非代码问题，但决定成败）

- 使用钉钉 OpenAPI / MCP 网关需遵守钉钉开放平台协议；**自有应用必须被授权服务认可**，源码注释已写明：*"Custom applications must be supported by the authorization service; passing an arbitrary ID does not authorize it."*（`docs/auth-exchange.md:34`）。
- 借用官方 ClientID（§3.2）不属于「自有应用」，风险高。
- 对外宣传不得暗示钉钉官方背书（Apache-2.0 商标条款 + 平台协议）。

---

## 5. 实测数据（本机，2026-10-20）

### 5.1 构建

| 项 | 结果 |
|---|---|
| 环境 | Debian 13 / 24 核 / Go 1.24.4 + 自动下载 `go1.26.7` 工具链 |
| 命令 | `go build -buildmode=pie -trimpath -ldflags="-s -w" ./cmd` |
| 冷构建 | ≈ 53 s（含工具链与模块下载） |
| 产物体积 | **50 MB**（CGO_ENABLED=1，动态链接 PIE） |
| 纯 Go 变体 | `CGO_ENABLED=0` 构建成功，**44 MB**，28 s |
| 官方 `make build` | 额外执行 `scripts/build/attach-runtime-payload.sh`，把准备好的载荷（macOS 会先 codesign）注入二进制的固定槽位；普通 `go build` 直接用仓库内嵌槽位 |

### 5.2 运行时

| 项 | 结果 | 说明 |
|---|---|---|
| `dws --version` | 0.345 s | 冷启动稳定在 0.33~0.38 s |
| `dws --help` | 0.330 s | 展示 24 个 MCP 服务 + 21 个工具命令 |
| `dws schema list -f json`（首次） | **9.8 s** | 现场装配 Schema 并写缓存 |
| 同上（二次） | 0.365 s | 命中 `~/.cache/dws/schema/<sha256>` |
| Schema 缓存体积 | **21 MB** | 安装器应预热，否则首次调用体验很差 |
| `dws doctor` | 网络可达 mcp.dingtalk.com（343 ms）；runtime context 缺失仍报 ready | 载荷缺失可接受 |
| 载荷物化 | 首次运行在二进制同级释放 `libx7k2m9p4q1w8.so`（1.69 MB），sha256 与 `third_party/.../linux/amd64/libx7k2m9p4q1w8.so` 完全一致 | 证明载荷确实内嵌并按平台释放到 exe 目录 |
| `dws auth status`（未登录） | `{"success":true,"authenticated":false}` | 未登录不报错，便于探活 |

### 5.3 协议探测

| 探测 | 结果 |
|---|---|
| `GET /cli/clientId` | `200 {"result":"dingmbw5n9ktkkbbjv3g","success":true}`（匿名） |
| `POST mcp-gw/server/<hash>` 无 token | `400 {"error":"Missing service_id or access_key"}` |
| `POST` 同上 + `Authorization: Bearer invalid` | 同样返回 `Missing service_id or access_key`（缺失与非法 token 走同一兜底文案） |

> 说明：这两种探测都无法区分「token 非法」与「token 类型不被接受」，所以「自有应用 token 是否被网关接受」仍是头号待验证项（§7.1）。

---

## 6. 四条集成路线

### 6.0 路线对比

| 维度 | A 自编译+子进程 | B Fork+Overlay | C 协议级自研 | D 自有应用+OpenAPI |
|---|---|---|---|---|
| 是否用官方二进制 | 否（自编译） | 否（自编译+改） | 否 | 否 |
| 是否依赖钉钉服务端 | 是 | 是 | 是 | 是（API） |
| 是否依赖官方应用身份 | 可选 | 可选/可换 | 可选 | 否 |
| 能力覆盖 | 1501 工具全量 | 全量（可裁剪） | 需逐个实现 | 取决于应用权限 |
| 工作量 | 1~2 人周 | 3~6 人周 + 持续同步 | 2~4 人周（子集） | 取决于范围 |
| 维护成本 | 低（跟随上游 tag） | 高（internal 包耦合 + 高频变更） | 中（协议稳定，语义要追） | 低 |
| 法律风险 | 中（取决于凭证来源与载荷处理） | 中 | 低 | **低** |
| 适合 | 桌面/服务端宿主、Agent 集成 | 白标产品、命令面裁剪 | 多语言栈、移动/边缘、深度嵌入 | 合规优先、能力自建 |

### 6.1 路线 A：自编译二进制 + 子进程（推荐起点）

**做法**

1. 固定上游 tag（如 `v1.0.65`）自编译；对外分发前用空槽位替换 `internal/runtimepayload/assets/*.payload`（去载荷，需改代码）、用 `CGO_ENABLED=0`（去 SafeChat）、移除 AEM 遥测（去 clitrack）。
2. 宿主 App 以 sidecar 形式随包分发目标平台二进制（macOS universal / Linux / Windows × amd64/arm64），或只带目标平台。
3. 认证：宿主自己完成 OAuth，拿到 code 后 `dws auth exchange --code-stdin --client-id <自有应用>`；或直接用 `DWS_CLIENT_ID/SECRET` + `--device`。
4. 运行环境统一注入：
   ```bash
   DWS_CONFIG_DIR=<App 数据目录>/dws
   DO_NOT_TRACK=1
   DWS_NO_UPDATE_CHECK=1
   DINGTALK_DWS_AGENTCODE=<你的产品代号>
   ```
5. 一律 `--format json`，按退出码分类错误；写操作先 `--dry-run`，再加 `--yes`。
6. 安装时预热 Schema 缓存（跑一次 `dws schema list`），避免首调 10 s。

**优点**：几乎零改造；官方文档明确「同进程多 root 并发不安全，需要并发请用独立进程」（`docs/delegator-user-id.md:58`），子进程模型正好契合；升级隔离简单。

**缺点**：50 MB 体积、单次 0.35 s 启动（高频调用需常驻或批处理）、输出格式在新旧两套 envelope 间并存（见 §7.3）。

**参考调用形态（TypeScript）**

```ts
import { spawn } from "node:child_process";

const ENV = {
  ...process.env,
  DWS_CONFIG_DIR: `${appDataDir}/dws`,
  DO_NOT_TRACK: "1",
  DWS_NO_UPDATE_CHECK: "1",
  DINGTALK_DWS_AGENTCODE: "my-app",
};

export async function dws(args: string[], timeoutMs = 60_000) {
  return new Promise((resolve, reject) => {
    const child = spawn(dwsPath, [...args, "-f", "json"], { env: ENV });
    let out = "", err = "";
    const timer = setTimeout(() => child.kill("SIGKILL"), timeoutMs);
    child.stdout.on("data", (b) => (out += b));
    child.stderr.on("data", (b) => (err += b));
    child.on("close", (code) => {
      clearTimeout(timer);
      let body: any = null;
      try { body = JSON.parse(out); } catch { /* 非 JSON 输出 */ }
      // 兼容两套契约：ok/outcome/data 与 success/result
      if (code === 0 && body?.ok !== false) return resolve(body?.data ?? body);
      reject(Object.assign(new Error(body?.error?.message ?? err || `exit ${code}`), {
        exitCode: code, category: body?.error?.category, reason: body?.error?.reason, body,
      }));
    });
  });
}
```

### 6.2 路线 B：Fork + edition overlay（白标/裁剪）

`pkg/edition` 是官方预留的「开源核心 + 私有发行版」扩展点（`edition.go:97-199`），钩子覆盖：

```go
// 伪代码：宿主 main.go 在 Execute 之前安装 overlay
edition.Override(&edition.Hooks{
    Name: "myapp", IsEmbedded: true, HideAuthLogin: true,
    ConfigDir: func() string { return "/path/to/appdata/dws" },
    AuthClientID: "<自有 appKey>", AuthClientFromMCP: false,
    MergeHeaders: func(base map[string]string) map[string]string { ... },
    VisibleProducts: func() []string { return []string{"contact","calendar","todo"} },
    StaticServers: func() []edition.ServerInfo { ... },   // 私有网关
    DiscoveryURL: "https://your-gateway/mcp",            // 端点隔离
    RegisterExtraCommands: func(root *cobra.Command, caller edition.ToolCaller) { ... },
    TokenProvider / SaveToken / LoadToken,               // 自有 token 体系
})
```

入口本身只有薄薄一层（`pkg/cli/cli.go`）：

```go
func main() { os.Exit(cli.Execute()) }
```

**限制**：`pkg/` 只导出 `Execute / SetVersion / MCPIdentityHeaders`；真正的业务都在 `internal/`。Go 的 internal 规则意味着**外部模块无法 import，只能 fork 后改**。同时 `ExecuteWithTelemetry` 直接读 `os.Args`、写 `os.Stdout/Stderr`（`internal/app/root.go:99-227`），所以「嵌入」= 宿主起一个进程，而不是同进程调用函数（除非你继续改 fork）。

**代价**：上游 2026-10 平均每天 10~40 个 commit、每周数个 release；fork 越深，rebase 越痛。建议只改 `main.go` + overlay 文件，把 diff 控制在 200 行内。

### 6.3 路线 C：协议级自研瘦客户端（真正意义上的「脱离」）

需要实现的最小闭环：

1. **登录**：OAuth 设备流（`login.dingtalk.com/oauth2/device/code.json` → `token.json`，`internal/auth/device_flow.go:424-462`）或宿主回传授权码；或直接模式 `api.dingtalk.com/v1.0/oauth2/userAccessToken`。
2. **MCP**：`initialize`（协议版本 `2025-03-26`）→ `notifications/initialized` → `tools/list` / `tools/call`，Bearer token，端点取自 `internal/syncdata/endpoints.go`。
3. **协议细节**：`Accept: application/json, text/event-stream`；错误体分类（`dwsGatewayErrors`：`TOKEN_VERIFIED_FAILED / USER_TOKEN_ILLEGAL`）；分页 cursor。
4. **准入检查**：`/cli/cliAuthEnabled`（否则用户会在业务调用时才莫名失败）。
5. **写操作**：PAT 授权流（否则只能只读）。

**可行但别低估**：1501 个工具的「参数整形」有大量产品特化逻辑（分页、ID 解析、dry-run 只读白名单、写后回读、限流重试），这些才是 dws 的真正价值。工具数还是高度长尾的：AI 表格 285、群聊 240、文档 99、表格 99，前 4 个产品就占了近一半；只搬高频只读子集（通讯录 68 / 日历 49 / 待办 44 / 审批 38）是更现实的起点。

### 6.4 路线 D：自有应用 + OpenAPI（合规兜底）

如果你要的是「把钉钉能力接进我的产品」，而不是「复刻 dws」：

- 用自己的 appKey/appSecret 换 app token，直接调 `api.dingtalk.com` / `oapi.dingtalk.com`（`dws api` 就是这条路的现成范本，`internal/app/api_command.go`）。
- 优点：无第三方二进制、无载荷、无官方应用依赖，权限与审计完全自有。
- 缺点：没有 1501 工具的现成目录；每个 API 的权限、分页、错误要自己处理。
- 适合作为 A/C 的**降级通道**：MCP 不可用时退回 OpenAPI。

### 6.5 隐藏加分项：Schema → 自家 Agent 工具

`dws schema --all -f json` 输出 `canonical_path / cli_path / parameters / effect / confirmation / examples`，可直接生成：

- OpenAI / Anthropic function-calling schema；
- 或一个薄 MCP Server（每个 tool 转发到 `dws <cli_path> -f json`）。

这样你的自定义应用无需理解钉钉，只需理解「CLI 契约」，且随上游升级自动获得新工具（用上游 `schema-compatibility` 门禁或自建契约 diff 做版本校验）。

---

## 7. 风险清单与实测验证计划

### 7.1 头号未知：网关是否接受「自有应用」的 token

源码只能证明「登录能拿到 token」，不能证明「mcp-gw 接受该 token」。两种可能：

- **接受**（token 只承载用户身份）→ 路线 A/B/C 全部成立，自有应用是最干净的方案。
- **拒绝**（网关校验 token 必须属于 DWS 官方应用）→ 只能蹭官方 ClientID（合规风险）或转路线 D。

**验证步骤（1 小时内可完成）**

```bash
# 1) 用自有应用设备流登录（不碰浏览器）
dws auth login --device --client-id "$APPKEY" --client-secret "$APPSECRET" --format json

# 2) 看组织准入：若返回 cli_not_enabled / user_not_allowed / channel_required，先解决组织侧
dws auth status --format json

# 3) 第一次 MCP 调用（只读）
dws contact user get-self --format json
#   ✔ 返回 userId        → 网关接受自有应用，路线全通
#   ✘ TOKEN_VERIFIED_FAILED / USER_TOKEN_ILLEGAL → 网关只认官方应用，转 D 或谈渠道合作

# 4) 对照：自有应用 App Token 是否能直连 OpenAPI
dws api GET /v1.0/contact/users/me --format json
```

### 7.2 组织准入

- 需要企业管理员在开发者后台开启 CLI 能力；若不开启，任何客户端（包括官方）都不可用。
- 若你的产品面向多租户，**每个客户组织都要单独开启**，这是产品化的最大阻力，需要在商务/交付层面解决，而不是技术层面。

### 7.3 输出契约不一致

- 新命令是统一 envelope `{ok, outcome, data, error, meta}`（`internal/output`）。
- 仍有大量 legacy 输出 `{success, result, ...}`；实测 `--mock` 与校验失败路径也返回 `{error:{...}}` 而非 `ok:false`。
- 统计：显式声明 `OutputRollout` 的 208 处中，`unified_active` 192、`dual_validate` 9、`legacy_only` 7，其余未声明的走 legacy。
- **集成建议**：解析层做兼容（先看 `ok`，再看 `success`，再看 `error`），并锁定上游版本；用 `schema` 的 `result` 声明做字段校验。

### 7.4 其他风险与缓解

| 风险 | 影响 | 缓解 |
|---|---|---|
| 上游高频变更（119 个 release） | 接口/参数漂移 | 锁 tag；每次升级跑 `dws schema --all` 做契约 diff；只跟随 stable |
| `dws upgrade` 覆盖自编译二进制 | 用户一点升级就「回官方」 | `IsEmbedded=true` 或删除命令；同时禁用版本检查 |
| 专有载荷再分发 | 法律风险 | 构建时剔除 `runtimepayload`，接受 `x-dingtalk-ext` 缺失 |
| SafeChat 静态库 | 许可不明、CGO 限制交叉编译 | `CGO_ENABLED=0`，禁用加密消息相关命令 |
| AEM 遥测 SDK 无 LICENSE | 供应链风险 | 移除 `internal/clitelemetry` 与 `telemetry` 入口 |
| MAC 绑定加密 | 容器/换机后 token 失效 | 持久化 `DWS_CONFIG_DIR`；或 overlay 替换 TokenProvider |
| 同进程并发不安全 | 数据竞争/串号 | 子进程模型（官方建议），每请求一进程或用连接池化 sidecar |
| `--client-secret` 上 argv 泄漏 | 凭据泄露 | 只用环境变量或 `auth exchange --code-stdin` |
| 冷启动 10 s（Schema 首次） | 首调超时 | 安装期预热缓存（21 MB） |
| 启动 0.35 s × 高频 | 延迟叠加 | 批量命令、常驻 sidecar、或只对交互式场景用 CLI |

---

## 8. 建议方案（分阶段）

### 阶段 0：一周 PoC（不改一行上游代码）

1. 自编译（`CGO_ENABLED=0`，剔除载荷）。
2. 按 §7.1 跑通「自有应用登录 → 组织准入 → 第一条 MCP 调用」。
3. 若第一条 MCP 调用被拒，立刻切路线 D 验证 OpenAPI 权限，再评估是否需要谈渠道合作。

**判定门槛**：`contact user get-self` 返回真实 userId，且 `todo task list` 正常 → 路线 A 成立。

### 阶段 1：产品化封装（2~3 周）

- 做一个 sidecar 管理进程：负责登录态、Profile 选择、命令白名单、超时/重试、JSON 兼容解析、审计。
- 暴露稳定的内部 API 给自己的 App（HTTP/gRPC），把 `dws` 藏在后面。
- 打包：安装期预热 Schema、按平台裁剪二进制、注入 `DWS_CONFIG_DIR/DO_NOT_TRACK/DWS_NO_UPDATE_CHECK`。
- 安全：禁用 `--yes` 的默认透传；写操作强制 `--dry-run` 预览 + 用户确认；PAT 授权失败要给可执行的引导。

### 阶段 2：定制（按需）

- 需要白标/裁剪命令面 → 路线 B（overlay，diff 控制在 200 行）。
- 需要多语言/移动端/无 50 MB 依赖 → 路线 C，只搬 5~10 个高频只读命令，写操作继续走 sidecar。

### 阶段 3：正当化（长期）

- 与钉钉谈 `channelCode` 渠道合作（源码已支持 `DWS_CHANNEL` 与 channelScope），比 fork 更稳。
- 或转向「数字员工 / 机器人接入」模型（`dws dev connect` / `dingtalk-tag connect`），你的应用作为 Agent 宿主，而不是钉钉客户端。

---

## 9. 附录

### 9.1 关键文件索引

| 主题 | 文件 |
|---|---|
| 入口与执行链 | `cmd/main.go`、`internal/app/root.go` |
| 公开嵌入 API | `pkg/cli/cli.go`、`pkg/cli/identity.go` |
| 版本/租户扩展点 | `pkg/edition/edition.go`、`pkg/edition/default.go` |
| 端点常量 | `internal/auth/endpoints.go`、`pkg/config/constants.go`、`internal/syncdata/endpoints.go` |
| 登录/换票 | `internal/auth/oauth_provider.go`、`oauth_helpers.go`、`device_flow.go`、`app_credentials.go`、`app_token.go` |
| 准入闸门 | `internal/auth/oauth_helpers.go`（`cliAuthEnabled` / `superAdmin` / `sendCliAuthApply`） |
| 行为授权 PAT | `internal/pat/pat.go` |
| MCP 传输 | `internal/transport/client.go`、`stdio.go` |
| 业务透传与编排 | `internal/shortcut/runner.go`、`internal/helpers/helpers.go` |
| 输出契约 | `internal/output/`、`internal/cli/`（Schema） |
| 本地安全 | `internal/security/`、`internal/keychain/` |
| 插件 | `internal/plugin/`（`plugin.json`、hooks、stdio MCP） |
| 原生载荷 | `third_party/runtimepayload/20260909/NOTICE.md`、`scripts/build/attach-runtime-payload.sh` |
| 专有加密 | `internal/msgcrypto/cipher_safechat.go` / `cipher_stub.go` |
| 遥测 | `internal/telemetry/`、`internal/clitelemetry/` |
| 集成文档 | `docs/auth-exchange.md`、`docs/delegator-user-id.md`、`docs/delegator-business-integration.md`、`docs/runtime-context.md`、`docs/agent-code.md` |

### 9.2 环境变量速查（集成相关）

| 变量 | 作用 |
|---|---|
| `DWS_CONFIG_DIR` | 配置/Token/日志目录（App 私有化必设） |
| `DWS_CLIENT_ID` / `DWS_CLIENT_SECRET` | 自有应用凭证（必须成对） |
| `DWS_CHANNEL` | 发行渠道码（影响组织 channelScope 判定） |
| `DWS_TRUSTED_DOMAINS` | MCP 域名白名单（默认 `*.dingtalk.com,*.dingtalk.io`） |
| `DWS_NO_UPDATE_CHECK` | 关闭版本检查 |
| `DO_NOT_TRACK` | 关闭遥测 |
| `DWS_AUDIT` / `DWS_AUDIT_DIR` / `DWS_AUDIT_FORWARD_URL` | 审计开关、目录、远端转发 |
| `DINGTALK_DWS_AGENTCODE` | 宿主自报 agent 身份（PAT 授权键） |
| `DWS_AGENT_PRODUCT` | 消息展示身份（IM 侧「AI 发送」标识） |
| `DWS_RUNTIME_CONTENT_SCAN*` | 内容扫描（安全侧） |

### 9.3 自编译最小命令

```bash
# 纯 Go（无 SafeChat、无 CGO 交叉编译友好）
CGO_ENABLED=0 go build -trimpath -ldflags="-s -w" -o dws ./cmd

# 官方完整构建（重新注入并签名运行时载荷 + SafeChat）
make build

# 自检
./dws version -f json
./dws schema list -f json | head
```
