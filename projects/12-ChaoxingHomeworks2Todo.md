# aquamarine5/ChaoxingHomeworks2Todo

> 本卡片基于 `repos/ChaoxingHomeworks2Todo` 全部 Kotlin 源码（5 文件 211 行）核对。该仓库是**未完成的骨架**，下文对每一处「未实现」都标明了具体函数。

| 项 | 内容 |
|---|---|
| 仓库地址 | https://github.com/aquamarine5/ChaoxingHomeworks2Todo |
| Star | 1（2026-10 抓取） |
| 主语言 | Kotlin（Spring Boot 3.4 + OkHttp + MSAL） |
| License | 无 License 文件 |
| 最近提交 | 2025-03-09（`9f5bb4f xz`） |
| 项目类型 | 自动化（目标含写操作：写 Microsoft To Do）—— 实际仅登录骨架 |
| 与「信息获取」需求契合度 | ★☆☆☆☆ |
| 代码规模 | 14 文件；Kotlin 211 行（`IndexController.kt` 93、`ChaoxingHttpClient.kt` 71、`ChaoxingHomeworksHelper.kt` 14、`ChaoxingHomeworks2TodoApplication.kt` 20、测试 13） |

## 一句话定位

一个「把学习通作业同步成 Microsoft To Do 待办」的构想：**只完成了学习通登录（AES 加密）与微软 OAuth 跳转两段脚手架**，作业抓取与待办写入均为空实现，没有 README。

## 覆盖的信息域

| 业务域 | 支持 | 实现方式（接口/页面解析） | 备注 |
|---|---|---|---|
| 课程列表 | 部分（仅常量） | 只定义了一个 URL 常量 `URL_COURSE_QUERY = "https://mooc1-api.chaoxing.com/mycourse/backclazzdata?view=json&rss=1"`（`ChaoxingHomeworksHelper.kt:9`） | `getCourses()` 函数体为空（`ChaoxingHomeworksHelper.kt:12-14`），**没有发出任何请求** |
| 章节与任务点 | ❌ | — | 未实现 |
| 作业列表/详情 | ❌ | — | 未实现。仓库名虽为 Homeworks2Todo，但**全仓库没有一处作业列表/详情请求或解析** |
| 考试安排 | ❌ | — | 未实现 |
| 通知 | ❌ | — | 未实现 |
| 课程资料 | ❌ | — | — |
| 课表 | ❌ | — | — |
| 云盘 | ❌ | — | — |
| 消息/IM | ❌ | — | 只有向 Microsoft Graph 取 `/me` 的演示（`IndexController.kt:48`），与学习通无关 |

## 关键接口（从代码提取，注明文件:行）

| 用途 | 方法 | URL / 路径 | 关键参数 | 出处 |
|---|---|---|---|---|
| 学习通登录 | POST（form） | `https://passport2.chaoxing.com/fanyalogin` | `fid=-1`、`uname=<AES(手机号)>`、`password=<AES(密码)>`、`refer=https%3A%2F%2Fi.chaoxing.com`、`t=true`、`forbidotherlogin=0`、`validate=""`、`doubleFactorLogin=0`、`independentId=0`、`independentNameId=0` | `ChaoxingHttpClient.kt:17`、`:44-55` |
| 登录加密 | — | 本地 | AES/CBC/PKCS5Padding，**key 与 IV 同为** `u2oh6Vu^HWe4_AES`，输出 Base64 | `ChaoxingHttpClient.kt:16`、`:63-70` |
| 课程列表（**仅常量，未调用**） | GET（未实现） | `https://mooc1-api.chaoxing.com/mycourse/backclazzdata?view=json&rss=1` | `view=json`、`rss=1` | `ChaoxingHomeworksHelper.kt:9` |
| 微软 OAuth 授权入口 | GET（返回 URL 字符串） | `https://login.microsoftonline.com/common/oauth2/v2.0/authorize` | `client_id`、`response_type=code`、`redirect_uri`、`response_mode=query`、`scope`、`state=UUID` | `IndexController.kt:56-72` |
| 微软 OAuth 回调 | GET | `/graph/redirect` | `code`、`state`、`session_state` | `IndexController.kt:74-75` |
| 微软换 token | POST（form） | `https://login.microsoftonline.com/common/oauth2/v2.0/token` | `client_id`、`scope`、`code`、`client_secret`、`grant_type=authorization_code`、`redirect_uri` | `IndexController.kt:77-87` |
| 取当前用户（演示） | GET | `https://graph.microsoft.com/v1.0/me` | `Authorization: Bearer <accessToken>` | `IndexController.kt:48-50` |
| 待办写入 | — | **不存在** | 只申请了 `Tasks.ReadWrite` 权限（`application.properties:8`），无任何调用 `graph.microsoft.com/v1.0/me/todo/lists/.../tasks` 的代码 | — |

## 登录与会话

- 登录方式（账号密码 / 短信 / 扫码 / cookie 导入）：**仅手机号 + 密码**，且 `phoneNumber` 声明为 `Int`（`ChaoxingHttpClient.kt:18`），无法处理非纯数字账号或超长学号。
- 是否 AES 加密、密钥：**是**。`TRANSFER_KEY = "u2oh6Vu^HWe4_AES"`（16 字节）同时用作 AES 密钥与 IV，模式 `AES/CBC/PKCS5Padding`，Base64 输出（`ChaoxingHttpClient.kt:16`、`:63-70`）。用户名和密码都加密。这是本仓库唯一有复用价值的部分。
- 会话持久化方式：自建 `CookieJar` 实现，键为 `url.host`，值存 `MutableMap`（`ChaoxingHttpClient.kt:19-29`）——**纯内存、进程内有效**，无落盘、无刷新。`login()` 发完请求后**不检查响应**（`:57-59` 的注释就是 `// Handle response if needed`），登录成功与否都返回 client。
- 关键文件：`chaoxing/ChaoxingHttpClient.kt`（登录 + 加密 + CookieJar）、`chaoxing/ChaoxingHomeworksHelper.kt`（空实现）、`msgraph/IndexController.kt`（微软 OAuth）、`ChaoxingHomeworks2TodoApplication.kt`（OkHttp Bean）。

## 架构与工程质量

- 目录结构：`chaoxing/` 与 `msgraph/` 两个包，各 1–2 个类；Spring Boot 标准 `src/main/{kotlin,resources}`。
- 依赖：Spring Boot 3.4.3（web/security/oauth2-client/thymeleaf/jdbc）、Kotlin 1.9.25、Java 21、msal4j 1.19.1、OkHttp 4.12、kotlinx-coroutines、fastjson2、spring-dotenv（`build.gradle:21-37`）。依赖选得很重（引了 Thymeleaf 与 JDBC 但都没有使用痕迹）。
- 测试：只有 `contextLoads()`（`ChaoxingHomeworks2TodoApplicationTests.kt:9-11`），**不验证任何业务**。
- 文档质量：**无 README**（仓库根只有构建文件与 `src/`）。
- 明显缺陷（可验证）：
  - `getCourses()` 是空函数（`ChaoxingHomeworksHelper.kt:12-14`），整个抓取链路不存在。
  - `login()` 忽略响应体（`ChaoxingHttpClient.kt:57-59`），密码错误也会「成功」返回。
  - `/graph/redirect` 把 token 解析成局部变量后**既不返回也不保存**（`IndexController.kt:90-91`），授权流程断在这里。
  - `/graph/graph` 返回视图名 `"graph"`（`IndexController.kt:53`），但 `src/main/resources/` 下**没有 `templates/` 目录**，只有 `application.properties` → 运行到该端点会因找不到模板报错。
  - `@RequestMapping("/graph")` 类级前缀 + `@GetMapping("/graph")` 方法级路径 → 实际路径是 `/graph/graph`（`IndexController.kt:25`、`:40`），与 `graph.redirect-url` 配的 `/login/oauth2/code/azure`（`application.properties:4`）对不上，OAuth 回调实际走的是自写的 `/graph/redirect`。
  - 客户端凭据从环境变量读（`GRAPH_CLIENT_SECRET` 等，`application.properties:3-7`），但没有提供样例文件。

## 可复用性评估

**抓到的字段**
- 学习通侧：**无**。没有任何作业/考试/课程字段被解析。
- 微软侧：`/me` 的原始 JSON 字符串透传到模板（`IndexController.kt:51`），字段未建模。
- 唯一「数据」是登录时写入 CookieJar 的 Cookie（未导出）。

**能不能直接当「学习通信息获取接口层」用**
- **不能，差得最远**。它只有「登录请求」和「一个课程列表 URL 常量」两块，既没有发请求也没有解析。作为接口层，它连一个可用字段都提供不了。

**优点**
- 登录请求体最完整：比 `chaoxing_qq_notification`（GET + 明文密码）和 `XuexitongJob`（明文 POST）都正确，给出了 `fanyalogin` 的 **AES 加密**写法（key/IV = `u2oh6Vu^HWe4_AES`），且字段含 `independentNameId`（其他实现都没有）。
- 这个 AES key 与超星网页端登录用的传输密钥一致，是「正确登录姿势」的最小样本，约 10 行可移植到任何语言。
- `mycourse/backclazzdata?view=json&rss=1` 这个 JSON 课程列表端点（与 `calendar` 用的 `mycourse?rss=1` 不同路径）可作为一个待验证的候选。

**局限 / 坑**
- 作业抓取、待办写入全部未实现；仓库名与内容不符，**不能按名字判断功能**。
- 无 License、无 README、无有效测试，2025-03 后只有一次 `xz` 提交。
- 登录不校验响应、OAuth 流程断裂、缺 Thymeleaf 模板，直接跑不通。
- 只支持 `Int` 手机号登录，无 cookie 导入、无短信/扫码。
- 无通知域、无得分域、无考试域。

## 结论

**只是一个登录脚手架，不能用于信息获取。** 它的唯一价值是提供了 `fanyalogin` 的 AES-CBC 加密参数（key=IV=`u2oh6Vu^HWe4_AES`）与完整表单字段，可作为「正确登录方式」的对照样本；`mycourse/backclazzdata?view=json&rss=1` 可作为一个未验证的课程 JSON 候选端点。作业、考试、通知三个域**全部未实现**，Microsoft To Do 写入也只有权限声明、没有代码。
