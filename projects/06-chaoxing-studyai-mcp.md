# Erich1566/chaoxing-studyai-mcp

> 本卡片的重点结论：**这不是一个 MCP Server，而是一个"授权向导 + 令牌保活 + stdio→HTTP 桥接"**。它自己不实现任何工具，工具全部在超星云端；而且它对接的是**智雅（StudyAI）开放平台**，不是学生端主站。

| 项 | 内容 |
|---|---|
| 仓库地址 | https://github.com/Erich1566/chaoxing-studyai-mcp |
| Star | 0（2026-10 抓取） |
| 主语言 | JavaScript（Node ≥18，纯 ESM） |
| License | MIT |
| 最近提交 | 2026-09-23 |
| 项目类型 | **配置向导 / 令牌保活 / 协议桥接**（非信息获取实现） |
| 与「信息获取」需求契合度 | ★☆☆☆☆ |
| 代码规模 | 7 个文件、728 行 `.mjs`（`setup.mjs` 371、`keepalive.mjs` 171、`bridge.mjs` 116、`status.mjs` 70）；**无 `package.json`，零依赖** |

## 一句话定位

帮你在智雅平台申请一对 OAuth 密钥，然后在本地跑一个 stdio MCP 桥，把 Claude Desktop / Cursor 的 MCP 请求**原样转发**到 `https://api.chaoxing.com/openai/studyai/data`。

## 覆盖的信息域

| 业务域 | 支持 | 实现方式（接口/页面解析） | 备注 |
|---|---|---|---|
| 课程列表 | ⚠️ 部分 | 远端工具 `get_my_teach_course_list` | **"我教的"课程**——教师视角，非学生选课 |
| 章节与任务点 | ❌ | — | 无 |
| 作业列表/详情 | ❌ | — | 无 |
| 考试安排 | ❌ | — | 无 |
| 通知 | ❌ | — | 无 |
| 课程资料 | ⚪ | 仅"与课程智能体对话"（`studyAi_agent_talk`）可间接问 | 不是结构化资料获取 |
| 课表 | ❌ | — | 无 |
| 云盘 | ❌ | — | 无 |
| 消息/IM | ❌ | — | 无 |
| 课程图谱资源 | ⚪ | scope `topic:resource:read:*` | README 称"支持测试"，但**以 `tools/list` 实时返回为准** |

## 关键接口（从代码提取）

| 用途 | 方法 | URL / 路径 | 关键参数 | 出处 |
|---|---|---|---|---|
| OAuth 授权页 | GET（浏览器打开） | `https://api.chaoxing.com/auth/oauth2/authorize` | `client_id`、`redirect_uri`、`scope`、`response_type=code` | `scripts/setup.mjs:33` |
| 换取令牌 | POST | `https://api.chaoxing.com/auth/oauth2/token` | `grant_type=authorization_code`、`client_id`、`client_secret`、`code`、`redirect_uri` | `scripts/setup.mjs:34, 266-273` |
| 刷新令牌 | POST | `https://api.chaoxing.com/auth/oauth2/token` | `grant_type=refresh_token` | `scripts/keepalive.mjs:22, 125` |
| **MCP 数据端点** | POST | `https://api.chaoxing.com/openai/studyai/data` | `Authorization: Bearer <access_token>`、JSON-RPC body | `scripts/bridge.mjs:21, 77-96` |
| 凭证有效性探测 | POST | 同上 token 端点 | 用假 code `setup-probe-{ts}`，判断 `error !== 'invalid_client'` | `scripts/setup.mjs:86-93` |
| 本地回调 | GET | `http://localhost:{CX_PORT\|8765}/callback` | `code` | `scripts/setup.mjs:37-38, 248` |
| 工具清单探测 | POST | MCP 数据端点 | `{"jsonrpc":"2.0","id":1,"method":"tools/list"}` | `scripts/setup.mjs:294-306`、`scripts/status.mjs:57` |

### 它声称的"工具"其实是远端能力

| 工具名 | 功能 | 说明 |
|---|---|---|
| `get_my_teach_course_list` | 我教的全部课程 | README 称已验证返回真实数据（"2025新入职辅导员培训"等） |
| `get_course_clazz_list` | 某课程下班级列表 | 需 `courseId` |
| `studyAi_agent_talk` | 与课程智能体流式对话 | 需 `courseid`、`clazzids`、`content` |

**这三个工具在仓库里没有任何实现代码**——全部由超星云端提供，本项目只做转发。README 自己写明："当前端点已开放的工具以 `tools/list` 实时返回为准……本工具链会原样透传平台能力，不做过往封装"。

## 登录与会话

- 登录方式：**OAuth2 authorization_code**（在智雅平台 `studyai.chaoxing.com` 个人工作台创建密钥）
- 加密：无 AES/DES；令牌为 JWT，1 小时过期，带 `grant_ver` 版本号
- 会话持久化：`~/.chaoxing-mcp/credentials.json`（client_id/secret）+ `token.json`（access/refresh/scope/expires_in/obtained_at）
- 保活：`keepalive.mjs` 定时刷新；README 给了 cron（`*/15 * * * *`）与 Windows 计划任务两种方式
- 关键文件：`scripts/setup.mjs`、`scripts/bridge.mjs`、`scripts/keepalive.mjs`

### 一个值得记下的坑

README 记录了智雅的 OAuth 实现缺陷：**刷新令牌时不会递增 `grant_ver`**，若沿用旧的版本号会返回 403 `grant_version_stale`。这是非常具体的一手经验。

## 架构与工程质量

- 目录结构：`scripts/{setup,bridge,keepalive,status}.mjs` 四个脚本，无 `src/`、无构建
- 依赖：**零**（只用 Node 内置 `http`/`fetch`/`fs`），连 `package.json` 都没有
- 测试：无
- 文档质量：README 相当详尽（244 行）——授权步骤、scope 组合规则、多客户端配置（Claude Desktop / Cursor / VSCode / Windows 计划任务 / cron）、常见错误都写了

## 可复用性评估

**优点**
- OAuth 向导的实现很完整，可作为"给第三方平台做 MCP 授权"的模板：
  - 假 code 探测凭证有效性（`setup.mjs:86-93`）——不消耗真实 code 就能验证 client_id/secret
  - 本地临时 HTTP 服务接 `code` 回调
  - 自动探测并写入多个 MCP 客户端配置（`writeClientConfigs`，`setup.mjs:308`）
  - 把 SSE 响应拆成纯 JSON 给 stdio 客户端（`bridge.mjs:90-95`）
- 零依赖，部署极轻
- MIT 许可
- README 诚实标注"工具以 `tools/list` 为准"，没有虚报能力

**局限 / 坑**
- **它不实现任何信息获取逻辑**。没有课程/作业/考试/通知的抓取代码，一行都没有
- **面向教师，不是学生**：`get_my_teach_course_list` 是"我教的课"，学生账号大概率拿不到
- **面向智雅平台，不是主站**：`api.chaoxing.com` + `studyai.chaoxing.com` 是超星的开放平台，与 `i.chaoxing.com` / `mooc1.chaoxing.com` 的学生端是两套体系。**它拿不到学生端的作业、考试、通知**
- 依赖平台发放密钥——普通学生无法自行开通，需要学校/机构在智雅平台配置
- 需要外部 cron/计划任务保活，否则 1 小时后失效
- 0 星、无测试

## 结论

**不能当"学习通信息获取接口层"用。**

原因有三层，逐层否掉：

1. **没有实现**——仓库里没有任何抓取代码，只是转发
2. **对象不对**——工具是教师视角（"我教的课"），学生账号用不上
3. **体系不对**——对接的是智雅开放平台（`api.chaoxing.com`），不是学生端主站（`i.chaoxing.com`/`mooc1.chaoxing.com`），后者才是作业/考试/通知所在

**它的真正价值是"授权向导"这一套工程模式**：假 code 探测、本地回调、多客户端配置写入、SSE→JSON 桥接。如果你要给自己的服务做类似的第三方授权接入，这 728 行是很干净的参考。

学生端信息获取请回到 A 类项目（`DanMo661/Xuexitong-mcp`、`DeliciousBuding/chaoxing`）。
