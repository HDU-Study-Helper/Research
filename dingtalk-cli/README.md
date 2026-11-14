# 钉钉 Workspace CLI（dws）源码分析与集成可行性

## 分析对象

- 仓库：`DingTalk-Real-AI/dingtalk-workspace-cli`（本地克隆 `../dingtalk-workspace-cli`，`v1.0.65` / `115ff55a`）
- 分析时间：2026-10-20
- 方式：源码通读 + 本机自编译 + 未登录态运行时探测（`clientId` 公开接口、MCP 网关无 token 探测、构建/启动耗时、Schema 缓存等）

## 结论先行

**技术上可行，但不是「自由了」，而是把依赖从「官方二进制」转移到「钉钉服务端 + 应用准入」。**

1. **没有二进制级防伪**：全仓库无运行时验签 / license 校验 / 指纹上报，服务端无法区分官方 dws 与自编译 dws。
2. **官方应用身份是公开的**：`GET https://mcp.dingtalk.com/cli/clientId` 匿名返回官方 appKey（实测），但属搭便车，不建议作为产品基础。
3. **真正的闸门在服务端**：登录后必查 `/cli/cliAuthEnabled`，按「组织开关 + 用户范围 + 渠道范围（`DWS_CHANNEL`）」放行。
4. **能力在服务端**：32 个产品 / 1501 个工具基本都是 `mcp-gw.dingtalk.com` 的 MCP 透传，CLI 只是「带契约与护栏的 MCP 客户端」。
5. **法律边界**：源码 Apache-2.0，但 `runtimepayload`（NOTICE 限制随官方构建分发）、SafeChat 静态库、AEM 遥测 SDK（无 LICENSE）不在其内。

## 四条路线

| 路线 | 评级 | 适用 |
|---|---|---|
| A. 自编译 + 子进程 sidecar | **8/10** | 一周级落地，官方也建议并发用独立进程 |
| B. Fork + `edition.Override` 白标 | 6/10 | 需裁剪命令面 / 自有网关 / 自有 token 体系 |
| C. 协议级自研瘦客户端 | 4/10 | 多语言栈、移动端；难在 1501 工具的语义兜底 |
| D. 自有应用 + OpenAPI | 7/10 | 最合规自主，但无现成能力目录（`dws api` 是范本） |

推荐组合：**A 起步 → 需要白标时转 B → 只搬高频子集时才做 C**，D 作降级通道。

## 头号待验证项（约 1 小时）

```bash
dws auth login --device --client-id "$APPKEY" --client-secret "$APPSECRET"
dws auth status                    # 是否被 cli_not_enabled / channel_required 拦截
dws contact user get-self          # 通过 → 路线全通；TOKEN_VERIFIED_FAILED → 网关只认官方应用
```

## 文档

| 文件 | 内容 |
|---|---|
| [dingtalk-cli-integration-feasibility.md](dingtalk-cli-integration-feasibility.md) | **主报告**：源码速览、耦合矩阵、认证双轨、服务端准入、许可证、实测数据、四条路线、风险与缓解、分阶段落地、可执行验证清单 |
| [官方二进制实测记录.md](官方二进制实测记录.md) | **官方 v1.0.65 未登录实测**：能拿到什么（1501 工具契约 / 30 事件 / 配置全表 / 公开端点）、拿不到什么、性能（缓存就绪 0.53s，未就绪 6–7s）、能否当后端 |
| `data/tools-compact.json.gz` | 1501 个工具的紧凑契约（去掉 alias 与 provenance，547 KB）：cli_path / canonical_path / effect / risk / confirmation / interface_mode / parameters |
| `data/events.json` | 30 个个人事件目录（含约束与 auth 身份） |
| `data/config-items.json` | 全部环境变量配置项定义 |

## 官方二进制实测要点（未登录）

- **静态资产全公开**：`dws schema --all` 导出 1501 工具 / 5652 参数 / 32 产品，含 100% examples、306 个 result 声明、62 个分页声明。
- **60% 工具是 composite**（907/1501）——依赖 CLI 编排而非 MCP 直调，自研客户端成本高；纯 MCP 直调只有 580 个，纯离线 14 个。
- **登录是唯一门**：无 token 时所有业务命令在本地读 `.data` 阶段即失败，根本不发网络请求。
- **性能坑**：Schema 缓存走 `XDG_CACHE_HOME`（不是 `DWS_CONFIG_DIR`）；不可写时每条命令 6–7s，可写时建缓存 9.5s / 之后 0.53s。
- **无 serve 模式**：`dws` 只能以子进程方式被调用；要当后端需自建 HTTP/gRPC 包装层或「契约转 MCP Server」。
