# zxf1023818103/calendar

> 本卡片基于 `repos/calendar` 实际 Java 源码（37 文件、1376 行）核对；接口签名方案与字段解析均引自具体文件行号。

| 项 | 内容 |
|---|---|
| 仓库地址 | https://github.com/zxf1023818103/calendar |
| Star | 1（2026-10 抓取） |
| 主语言 | Java（Spring Boot 2.2 + OkHttp + Jsoup + EWS Java API） |
| License | GPL-3.0 |
| 最近提交 | 2019-12-30（`62c39e4 Update settings UI.`） |
| 项目类型 | 只读信息获取（对学习通只读）+ 写入外部日历（Outlook/Exchange） |
| 与「信息获取」需求契合度 | ★★☆☆☆ |
| 代码规模 | 37 文件；Java 1376 行（`ChaoxingApiClient.java` 329 行、`LoginResult.java` 134 行、`ChaoxingApiRequestInterceptor.java` 113 行） |

## 一句话定位

一个本地跑的 Spring Boot 网页工具：输入学习通手机号密码 + Outlook 邮箱密码，登录后遍历「我的课程 → 课程活动列表」，把**未完成的活动（含作业/测验类任务）**解析出截止时间，写成 Outlook 日历约会。

## 覆盖的信息域

| 业务域 | 支持 | 实现方式（接口/页面解析） | 备注 |
|---|---|---|---|
| 课程列表 | ✅ | `GET https://mooc1-api.chaoxing.com/mycourse?rss=1` 返回 **JSON**（`result`/`channelList`），Jackson 映射（`ChaoxingApiClient.java:156-175`） | 课程 id 取 `channelList[].content.course.data[].id`，班级 id 取 `channelList[].key` |
| 章节与任务点 | ❌ | — | 未实现 |
| 作业列表/详情 | 部分 | `GET https://mobilelearn.chaoxing.com/ppt/activeAPI/taskactivelist` 返回 JSON `activeList`，只保留 `status==1`（未完成）（`ChaoxingApiClient.java:179-200`、`:259`） | 拿到的是「课程活动/任务点」，**未按 `activeType` 过滤**，作业混在活动里；详情靠 GET `taskInfo.url` 解析 HTML |
| 考试安排 | ❌ | — | 未实现（`activeList` 里可能有考试类活动，但代码不做区分，也没有专门的考试接口） |
| 通知 | ❌ | — | 未实现 |
| 课程资料 | ❌ | — | — |
| 课表 | ❌ | — | — |
| 云盘 | ❌ | — | — |
| 消息/IM | ❌ | — | — |

## 关键接口（从代码提取，注明文件:行）

| 用途 | 方法 | URL / 路径 | 关键参数 | 出处 |
|---|---|---|---|---|
| 账号登录（第一步） | POST（multipart/form-data） | `https://passport2-api.chaoxing.com/v11/loginregister` | `uname`、`code`（密码）、`loginType=1`、`roleSelect=true` | `ChaoxingApiClient.java:52-67` |
| 账号登录（第二步） | GET | 上一步响应里的 `url` 字段 | 由服务端下发，代码不硬编码 | `ChaoxingApiClient.java:77`、`:97-121` |
| 课程列表 | GET | `https://mooc1-api.chaoxing.com/mycourse?rss=1` | `rss=1` | `ChaoxingApiClient.java:156` |
| 课程活动/任务列表 | GET | `https://mobilelearn.chaoxing.com/ppt/activeAPI/taskactivelist` | `courseId`、`classId`、`uid=<登录返回的 puid>` | `ChaoxingApiClient.java:179-188` |
| 任务详情（HTML） | GET | `taskInfo.url`（接口下发的活动地址） | 无附加参数 | `ChaoxingApiClient.java:204` |
| 截止时间解析 | — | 详情页 HTML | Jsoup 取 `div.zwork` → `div.tmTimeNew > h4`，再用正则 `(\d+)-(\d+)\s*(\d+):(\d+)` 抓「月-日 时:分」 | `ChaoxingApiClient.java:211-232` |
| 请求签名（关键） | — | 所有 `mobilelearn` 请求 | `token=4faa8662c59590c6f43ae9fe5b002b42`、`_time=<毫秒>`、`inf_enc=md5(query&token&_time&DESKey)`、`DESKey=Z(AfY@XS` | `ChaoxingApiRequestInterceptor.java:46`、`:51`、`:79-96`、`:98-111` |
| 自建 API | POST | `/api/settings` | `username`、`password`、`email`、`emailPassword`（均为 form part） | `CalendarController.java:38-43` |
| 写 Outlook 日历 | EWS | `https://outlook.office365.com/ews/Exchange.asmx` | Exchange2010_SP2、WebCredentials | `EwsCalendarSyncClient.java:29-35`、`:63-73` |

## 登录与会话

- 登录方式（账号密码 / 短信 / 扫码 / cookie 导入）：**仅账号密码**，两段式：先 `v11/loginregister` 拿一个 `url`，再 GET 该 url 得到 `LoginResult`（含 `uid`、`puid`、`fid`、`uname`、`schoolname` 等）（`ChaoxingApiClient.java:51-121`）。
- 是否 AES 加密、密钥：登录**无 AES**（`code` 就是密码原文，走 multipart 而非 query）。但请求 `mobilelearn` 接口时有**签名**：`inf_enc = md5(按顺序拼接的 query & token & _time & DESKey)`，其中 `token` 与 `DESKey` 是硬编码常量（`ChaoxingApiRequestInterceptor.java:46-51`）。这是本仓库最有价值的发现。
- 会话持久化方式：`ApiClientCookieJar` + `ApiClientCookieRepository`，底层是 **H2 内存库**（`application.properties:1` `jdbc:h2:mem:test`）→ **进程重启即丢**，等于每次都要重新登录。`login()` 会先尝试用已存 cookie 直接 `doLogin()`，失败再删 cookie 走密码登录（`ChaoxingApiClient.java:123-152`）。
- 关键文件：`apiclient/ChaoxingApiClient.java`（全部抓取）、`apiclient/ChaoxingApiRequestInterceptor.java`（签名）、`apiclient/cookie/*`（cookie 持久化）、`calendar/EwsCalendarSyncClient.java`（写日历）、`CalendarController.java`（唯一入口）。

## 架构与工程质量

- 目录结构：标准 Spring Boot 分层 —— `apiclient/{model,cookie,exception}`、`calendar/`、`account/`、`webapp/`（原生 JS 设置页）。模型层用 `@JsonIgnoreProperties(ignoreUnknown = true)` 逐字段映射，字段名与超星 JSON 对齐（`LoginResult.java:29-63` 一次列了 30+ 字段）。
- 依赖：Spring Boot 2.2.2（web/data-jpa/cache/quartz）、OkHttp 4.2.2、Jackson、Jsoup 1.12.1、**ews-java-api 2.0**、H2（`build.gradle:28-42`）。
- 测试：`src/test/java/ChaoxingApiClientTests.java` 只有一个空测试方法 —— **但里面硬编码了真实手机号和明文密码**（`:14-15`），属于凭据泄漏，不可直接使用/转发。
- 文档质量：`README.md` 只有构建与运行 4 行命令 + 一个 JDK 路径报错的 workaround，没有接口说明。
- 明显缺陷（可验证）：
  - `getTaskUpdateResults()` 里 `updatedTasks` 先 `new ArrayList<>(existingTasks)` 再 `removeAll(existingTasks)`（`ChaoxingApiClient.java:295-296`）→ 永远为空，`UPDATED` 分支是死代码，任务改名/改期不会同步。
  - 截止时间只解析「月-日 时:分」，年份靠 `taskInfo.startTime` 推，且跨年判断只在 `startDateTime > dueDateTime` 时 +1 年（`:228-232`），跨年作业仍可能错。
  - `getTask()` 用 `matcher` 在**整个 body** 上找日期（`:216`），页面里任何一处「10-15 18:00」都会被当截止时间。
  - 登录依赖服务端下发的 `loginUrl`，`assert loginUrl != null`（`:99`）在 `-ea` 关闭时不生效。
  - 写日历是 `appointment.save()`，**无去重**（`EwsCalendarSyncClient.java:72`），重复运行会产生重复日程；`pushed` 字段只在 controller 里用一次（`CalendarController.java:54`）。
  - 硬编码 `server.port=80`（`application.properties:8`）且 `Main` 会 `Desktop.browse("http://localhost")`（`Main.java:17`），是桌面自用工具形态。

## 可复用性评估

**抓到的字段**
- 课程：`channelList[].content.course.data[].name`（课程名）、`data[].id`（courseId）、`channelList[].key`（classId）。
- 任务：`taskrefId`（从 `taskInfo.url` 的 query 取）、`nameOne`（任务名）、`detail`（详情页 `div.zwork` 内 `<p>` 文本）、`startTime`（毫秒时间戳）、`dueDateTime`（由页面文案解析）。
- 登录用户：`uid`、`puid`、`fid`、`uname`、`name`、`schoolname`、`phone`、`pic` 等（`LoginResult.java:29-63`）。
- 不抓：得分、批阅状态（只有 `status` 1/2 未完成/已完成）、考试安排、通知、章节、资料。

**能不能直接当「学习通信息获取接口层」用**
- 不能直接当，但**它的请求签名拦截器是这批项目里最值得复用的单点**：`token` + `_time` + `DESKey` + `inf_enc` 的 MD5 方案，是调用 `mobilelearn.chaoxing.com` 那套 JSON 接口的通用钥匙（`XuexitongJob` 调 `mobilelearn` 时反而没有带签名，说明部分接口免签、部分不免）。
- 作为接口层它还缺：只覆盖「活动/任务」一个域、无考试、无通知、无得分；解析只到「课程名 + 任务名 + 起止时间」，没有状态枚举（只有 1/2 数字）。

**优点**
- 唯一使用 `mooc1-api.chaoxing.com/mycourse?rss=1` 拿**结构化课程 JSON** 的项目（其余项目都是解析课程列表 HTML），这条路径对做「课程目录」接口最省事。
- 唯一实现 `mobilelearn` 接口签名的项目，签名算法有完整注释（`ChaoxingApiRequestInterceptor.java:66-77`）。
- `LoginResult` 模型把超星登录返回的用户信息字段全列了出来，可作为字段字典。
- 课程 → 班级 → 活动的三级遍历结构清晰，`getAllTasks()` 可直接改成「课程 × 任务」的通用抓取器。

**局限 / 坑**
- 2019 年的代码，`ppt/activeAPI/taskactivelist` 与 `mycourse?rss=1` 是否仍有效**未验证**；超星近年大量接口迁到 `mooc1-api`/`mobilelearn` 的新路径。
- H2 内存库导致 cookie 无法持久化，实际每次全量登录，容易触发风控。
- 测试文件里有真实手机号 + 明文密码，**使用前必须删除**；GPL-3.0 也限制了闭源集成。
- 只写 Outlook/Exchange（EWS 硬编码 office365 端点），与「通用信息获取」目标无关，属于业务外壳。
- 解析截止时间依赖 HTML 文案与整页正则，鲁棒性差。

## 结论

**签名方案与课程 JSON 接口是两份可直接取用的资产，抓取逻辑本身偏弱。** 若要做学习通信息获取接口层，建议从这里抄两样东西：①`inf_enc` 签名拦截器（调 `mobilelearn` 系接口的通用前置）；②`mycourse?rss=1` 的结构化课程列表（免去 HTML 解析）。其余部分（活动列表、截止时间解析、EWS 写入）覆盖窄、时间久、无测试，不宜直接依赖。**不含考试、不含通知、不含得分。**
