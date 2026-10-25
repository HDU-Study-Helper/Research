# xxszyh/keqi

> 本卡片基于 `repos/keqi` 实际源码（189 文件；Java 3216 行、内嵌 JS 548 行、Python 检查脚本 1425 行）核对，接口路径、就绪判定、字段清单均引自具体文件行号。

| 项 | 内容 |
|---|---|
| 仓库地址 | https://github.com/xxszyh/keqi |
| Star | 1（2026-10 抓取，与代码质量明显不匹配） |
| 主语言 | Java（Android，Java 8 语法）+ 内嵌 HTML/JS + Python（检查脚本） |
| License | MIT |
| 最近提交 | 2026-10-12（`18aef73 docs: publish latest Android and Windows development progress`） |
| 项目类型 | 只读信息获取（**架构上强制只读**）+ 本地提醒（无平台写操作） |
| 与「信息获取」需求契合度 | ★★★★☆ |
| 代码规模 | 189 文件；Java 3216 行（`mobile/src` + `shared/core-java` + `desktop/jvm`）、JS 548 行、Python 1425 行（全部为回归检查脚本） |

## 一句话定位

「课期」是一个安卓 App（另有 Windows 版）：用**官方网页登录**（App 不接触密码）拿 WebView Cookie，再用「路径白名单 + 页面就绪判定 + HTTP 202 时切 WebView 续读」的方式，只读地抓**学习通和中国大学 MOOC 的作业、测验、考试、互评**，存本机 SQLite，按 3 天/1 天/3 小时本地通知。

## 覆盖的信息域

| 业务域 | 支持 | 实现方式（接口/页面解析） | 备注 |
|---|---|---|---|
| 课程列表 | ✅ | 学习通：先解析 `/visit/interaction` 页面（`ChaoxingCourses.parse`，`ChaoxingCourses.java:92-111`），失败再 `GET https://mooc2-ans.chaoxing.com/mooc2-ans/visit/courselistdata`（`SyncEngine.java:63`）；MOOC：`learnerCourseRpcBean.getMyLearnedCoursePanelList.rpc` JSON（`MoocCourses.java:11`、`:20`） | 学习通课程身份 = `courseId:classId:cpi`（`ChaoxingCourses.java:83-90`），cpi 缺失时标 `pending` 并在后续补齐 |
| 章节与任务点 | ❌ | — | 不读章节、不读任务点进度（`ChaoxingReadPolicy` 白名单里没有章节路径） |
| 作业列表/详情 | ✅ | 列表：`GET https://mooc1.chaoxing.com/mooc2/work/list`（`ChaoxingTaskReader.java:64`）+ `Collectors.chaoxingList` 解析 `li[data]`（`Collectors.java:42-53`）；详情：GET `sourceUrl` 后 `Collectors.chaoxingDetail` 正则取时间（`Collectors.java:54-62`） | 列表给标题+状态，详情给「作答时间 x 至 y」的截止时间；详情失败保留旧截止并标 `deadlineObserved=false` |
| 考试安排 | ✅ | 两个源：`https://mooc1-api.chaoxing.com/exam-ans/exam/phone/examcode`（手机卡片）与 `.../exam/test/examcode/examlist`（桌面表格）（`ChaoxingExams.java:12-13`），`ChaoxingTaskReader.java:43` 串行读两源去重 | 明确区分 `examStart` 与 `due`；**永不请求 `exam/phone/start`**（`ChaoxingReadPolicy.java:18` 白名单不含 start，测试 `ChaoxingExamTests.java:58-59` 断言拒绝） |
| 通知 | ❌ | — | 全仓库无公告/通知接口。注意 `Store.java:12` 的 `notices` 表是**本地提醒队列**，不是平台通知 |
| 课程资料 | ❌ | — | 白名单允许 `/work/viewWork` 等作业页，但不读课件/资料 |
| 课表 | ❌ | — | — |
| 云盘 | ❌ | — | — |
| 消息/IM | ❌ | — | — |

## 关键接口（从代码提取，注明文件:行）

| 用途 | 方法 | URL / 路径 | 关键参数 | 出处 |
|---|---|---|---|---|
| 登录入口（交给官方页面） | WebView | `https://passport2.chaoxing.com/mlogin?fid=&newversion=true&refer=https%3A%2F%2Fmooc1-1.chaoxing.com%2Fvisit%2Finteraction` | `fid`、`newversion`、`refer` | `LoginNavigation.java:20-23` |
| 登录后课程首页（会话验证） | GET | `https://mooc1-1.chaoxing.com/visit/interaction` | 无 | `LoginNavigation.java:8` |
| 课程列表（备用） | GET | `https://mooc2-ans.chaoxing.com/mooc2-ans/visit/courselistdata` | `courseType=1`、`courseFid=<fid>`、`courseTeacherid=0`、`courseOrderBy=0` | `SyncEngine.java:63` |
| 课程入口（取 workEnc/openc/enc） | GET | `https://mooc1.chaoxing.com/visit/stucoursemiddle` | `courseid`、`clazzid`、`cpi`、`ismooc2=1`、`v=2` | `ChaoxingTaskReader.java:62` |
| 作业列表 | GET | `https://mooc1.chaoxing.com/mooc2/work/list` | `courseId`、`classId`、`cpi`、`ut=s`、`openc`、`enc=<workEnc>`、`t=<ms>`、`stuenc`、`isdisplaytable=2` | `ChaoxingTaskReader.java:64` |
| 作业详情 | GET | 列表项 `li[data]` 指向的 URL（如 `/mooc-ans/work/doHomeWorkNew?workId=`） | `workId` / `taskrefId` / `workid` | `Collectors.java:44-51` |
| 考试列表（手机） | GET | `https://mooc1-api.chaoxing.com/exam-ans/exam/phone/examcode` | 无 | `ChaoxingExams.java:12` |
| 考试列表（桌面表格） | GET | `https://mooc1-api.chaoxing.com/exam-ans/exam/test/examcode/examlist` | 无 | `ChaoxingExams.java:13` |
| 只读白名单 | — | 仅允许 `…/exam/phone/examcode`、`…/exam/test/examcode/examlist`、`…/exam/phone/task-list`、`/visit/interaction`、`/courselistdata`、`/stucoursemiddle`、`/studentcourse`、`/studentstudy`、`/mooc2/work/list`、`/work`、`/work/task`、`/work/dowork`、`/work/doHomeWorkNew`、`/work/selectWorkQuestionYiPiYue`、`/work/selectWorkQuestion`、`/work/doWork`、`/work/viewWork` | 路径后缀匹配 + 主机必须是 `chaoxing.com` 或子域 + HTTPS/443 | `ChaoxingReadPolicy.java:15-20` |
| 写操作拦截 | — | 课程级重定向放宽时，路径含 `submit`、`save`、`start`、`begin`、`answer`、`examnotes`、`delete`、`login`、`passport` 任一词一律拒绝 | 正则黑名单 | `ChaoxingReadPolicy.java:38-43` |
| MOOC 课程列表 | POST | `https://www.icourse163.org/web/j/learnerCourseRpcBean.getMyLearnedCoursePanelList.rpc?csrfKey=<NTESSTUDYSI>` | body `type=30&p=<page>&psize=8&courseType=<scope>` | `MoocCourses.java:11`、`:19-20` |
| MOOC 课程任务 | POST | `https://www.icourse163.org/web/j/courseBean.getLastLearnedMocTermDto.rpc`（回退 `getMocTermDto.rpc`） | `termId`，JSON 或 form | `SyncEngine.java:91-93` |
| 详情页就绪判定 | — | 详情 HTML 文本需匹配「作答时间/作业时间/答题时间/截止时间/结束时间 + 数字」或「题量 + 数字」 | — | `ChaoxingReadPolicy.java:33` |
| 验证码交接 | — | 文本匹配「请输入验证码/请完成验证/拖动滑块」→ 抛 `InteractionRequired`，交用户手动完成 | — | `ChaoxingReadPolicy.java:34` |

## 登录与会话

- 登录方式（账号密码 / 短信 / 扫码 / cookie 导入）：**官方网页登录**（账号密码/短信/扫码都由平台页面完成），App 内**没有任何密码输入或加密逻辑**；登录页由 `LoginNavigation.loginStart` 指向 `passport2.chaoxing.com/mlogin`，MOOC 指向 `icourse163.org`（`LoginNavigation.java:20-23`）。登录后 App 用「受保护页面 + 账号比对」证明会话有效（`Authentication.verify`，`Authentication.java:12-22`）。
- 是否 AES 加密、密钥：**不涉及平台密码加密**（不做登录请求）。本地会话备份用 Android Keystore 的 **AES/GCM/NoPadding**，密钥别名 `keqi.sessions`（`Secrets.java:15-31`）。
- 会话持久化方式：①WebView `CookieManager`（主存储）；②`Secrets` 加密快照存 `SharedPreferences("session_vault")`，仅在 Cookie 为空时回填（`Sessions.java:17-25`）；③多账号按 `sourceAccount` 校验，Cookie 与页面账号不一致即 `LoginRequired`（`ChaoxingReadPolicy.java:60`）。Cookie 来源是 `CookieManager.getInstance().getCookie(url)`（`Http.java:48`）。
- 关键文件：`Http.java`（传输 + 202/401/403 分类）、`ChaoxingReadPolicy.java`（只读白名单 + 就绪判定）、`ChaoxingRequests.java`（原生失败转浏览器续读）、`ChaoxingPageBrowser.java`（WebView 续读）、`ChaoxingCourses.java` / `ChaoxingTaskReader.java` / `ChaoxingExams.java` / `Collectors.java`（解析）、`Store.java`（SQLite）、`Sessions.java` / `Secrets.java`（会话）。

## 架构与工程质量

- 目录结构：`mobile/`（Android 外壳 + `assets/` 内置前端）、`desktop/`（Electron + JVM）、`shared/core-java/`（跨端领域模型）、`docs/`（8 篇设计文档）、`mobile/tests/` + `mobile/*_test.py`（回归）、`scripts/check_repo.py`（仓库自检）。
- 依赖：jsoup 1.18.3（解析）、ZXing 3.5.4（扫码）、Electron 44.7.0 / SQLite JDBC / JmDNS（桌面），全部在 `THIRD_PARTY.md` 列明版本与许可；无重量级框架，HTTP 用原生 `HttpURLConnection`。
- 测试：**本批 6 个仓库里唯一有实质测试的**。JVM 测试含 `ChaoxingReadTests.java`（26+ 项：202 续读、空列表 vs 未就绪、账号冲突、验证码交接、恶意 URL 拒绝）、`ChaoxingExamTests.java`（考试解析、跨年、去重、选课过滤、不请求 start 链接）、`DomainTests.java`、`ConnectionTests.java`；UI 层用 Playwright。`mobile/验证记录.md` 逐版本记录了多少项通过、哪些**未验证**（如实机锁屏通知、真实手机 WebView 续读）。
- 文档质量：**最高**。`README.md`、`CONTEXT.md`（领域术语表，区分「平台完成状态」与「人工处理标记」）、`docs/ARCHITECTURE.md`（含 mermaid 数据流 + 模块职责表 + 已知限制）、`docs/TESTING.md`、`docs/USAGE.md`、`DESKTOP_*` 三篇、`SECURITY.md`、`OPEN_SOURCE_AUDIT.md`。
- 值得注意的设计：
  - **HTTP 202 不是空数据**：`Http.responseError(202,"chaoxing")` 返回 `BrowserRequired`（`Http.java:15`），由 `ChaoxingRequests.get` 在登录态 WebView 里续读一次（`ChaoxingRequests.java:8-20`），避免把「页面未渲染」误判成「没有作业」。
  - **部分同步不清空**：`Store.ingest` 对 `deadlineObserved=false` 的条目保留旧 `due/rawDeadline/precision`（`Store.java:54`），并单独记 `deadlineCheckedAt`（`Store.java:50-51`）。
  - **身份哈希**：任务 id = SHA-256 前 16 字节，输入为 `platform|account|courseKey|sourceId|phase`（`Collectors.java:64`、`Core.java:70-72`），提交与互评用不同 `phase`，不会互相覆盖。

## 可复用性评估

**抓到的字段**
- 统一任务对象（`Collectors.task`，`Collectors.java:63-68`）：`id`、`platform`、`courseKey`、`courseTitle`、`sourceId`、`phase`（submit/peerreview/exam）、`title`、`kind`（homework/quiz/exam）、`sourceUrl`、`status`（**pending/done/unknown** 三态枚举，`Core.java:11-15`）、`due`、`precision`（exact/date_only/year_missing/year_confirmed/unknown）、`rawDeadline`、`deadlineObserved`。
- 考试额外字段：`examStart`、`rawStart`、`rawStatus`（`ChaoxingExams.java:48-49`、`:69`）。
- 本地附加：`firstSeen`、`lastSeen`、`deadlineCheckedAt`、`version`、`deadlineChanged`、`manualDue`、`localDone`、`snoozeUntil`（`Store.java:49-59`、`:26-37`）。
- 课程对象：`key`、`platform`、`title`、`courseId`、`classId`、`cpi`、`url`（`ChaoxingCourses.java:90`）。
- **不抓得分**：MOOC 侧读到 `studentScore/userScore/finalMark` 只用来推断 `status=done`（`Collectors.java:92-98`），不落库、不展示；学习通侧完全没有分数字段。

**能不能直接当「学习通信息获取接口层」用**
- **是本批最接近「可用的只读信息获取层」的一个**，但不能直接当库调用：它是 Android App，抓取逻辑与 `CookieManager`、`WebView`、`Context` 强耦合（`Http.java:48`、`ChaoxingPageBrowser.java`），没有对外 HTTP/RPC 接口（`desktop` 的局域网同步只交换任务与课程偏好，不复制平台会话或凭据，`CONTEXT.md:58-59`）。
- 若要复用，需要做的改造：把 `Http` 的 Cookie 来源抽象成可注入的 provider（现在硬依赖 `CookieManager`），把 `ChaoxingPageBrowser` 的 202 续读替换成服务端可用的方案（headless 浏览器），其余解析层（`Collectors`、`ChaoxingExams`、`ChaoxingCourses`、`Core`）**几乎可以原样移植**——它们只依赖 jsoup + org.json。
- 覆盖面上它比其余 5 个都全：课程 + 作业 + 考试 + 测验 + 互评，且同时支持学习通与 MOOC 两个平台。

**优点**
- **只读是被代码强制的，不是靠自觉**：路径白名单 + 写操作正则黑名单 + 单测断言「永不请求 exam/phone/start」（`ChaoxingReadPolicy.java:15-43`、`ChaoxingExamTests.java:45`、`:58-59`）。这一点对本项目「只读获取」的核心诉求最有价值。
- 状态三态化（pending/done/unknown）+ 截止时间精度（`precision`）+ 「未观测到就不覆盖旧值」，是**可以直接照搬的数据契约**，解决了「抓不到就当没有」的常见错误。
- 时间解析最稳：支持时间戳、`yyyy-M-d HH:mm[:ss]`、ISO 8601、无年份（标 `year_missing`）、跨年区间（`Core.java:20-52`）。
- 双平台抽象：`platform` 字段 + `task(...)` 工厂，MOOC 用同一套任务模型（`Collectors.java:71-107` 递归遍历嵌套课程 DTO 找 `contentType in (2,3,6)` 的任务）。
- 文档与验证记录极其克制，明确写出「未验证」的部分（实机锁屏通知、真实手机 WebView 续读）。

**局限 / 坑**
- **强依赖 Android WebView**：HTTP 202 只能靠登录态 WebView 续读（`ChaoxingPageBrowser.java:48-84`），服务端环境无法直接复用这条路径。
- 无平台写操作，但也因此**没有详情页题目内容**：作业详情只解析时间，不抓题干（`Collectors.chaoxingDetail` 只取日期）。
- **不含通知域**：公告/通知/站内信完全未覆盖（`docs/ARCHITECTURE.md:50-51` 也自认「通知公告不保证覆盖」）。
- 无得分/成绩单域。
- 只有 1 star，社区验证少；作者自述真实手机端仍有未验证项（`mobile/验证记录.md` 多处以「未验证」结尾）。
- 抓取是「逐课程串行 + 每页 sleep 300ms + 分页上限 50」（`ChaoxingTaskReader.java:34`、`SyncEngine.java:52`），课程多时一轮同步较慢。
- 平台接口属网页实现细节，作者明确声明无稳定性保证（`docs/ARCHITECTURE.md:50`）。

## 结论

**本批 6 个仓库中最适合作为「学习通只读信息获取」参考实现的一个**：它把「只读边界」写进了代码（白名单 + 黑名单 + 单测），把「抓不到 ≠ 没有」写进了数据模型（`deadlineObserved` / `precision` / 三态 status），并且同时覆盖课程、作业、考试、测验、互评五个域。代价是它与 Android 运行时绑死、无对外接口、无通知域、无得分域。若要做通用信息获取接口层，正确用法是**移植它的解析层与数据契约（MIT 许可允许），重写传输层与会话层**。
