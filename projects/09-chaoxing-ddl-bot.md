# AkaAny/chaoxing-ddl-bot

> 本卡片基于 `repos/chaoxing-ddl-bot` 实际 Go 源码（45 文件、1481 行）核对，接口与参数均摘自 `pkg/`、`internal/` 具体函数，行号可复查。

| 项 | 内容 |
|---|---|
| 仓库地址 | https://github.com/AkaAny/chaoxing-ddl-bot |
| Star | 3（2026-10 抓取） |
| 主语言 | Go（go 1.16） |
| License | 无 License 文件 |
| 最近提交 | 2021-05-17（仓库内 git 记录 `ec1fec5 init project`，2021-05-16） |
| 项目类型 | 只读信息获取 + 自建 HTTP API（无写操作） |
| 与「信息获取」需求契合度 | ★★☆☆☆ |
| 代码规模 | 45 文件；Go 1481 行（`pkg/chaoxing` 5 文件 294 行，`pkg/cas` 5 文件 134 行 + 内嵌 `des.js` 866 行） |

## 一句话定位

杭电（HDU）校内的「作业 DDL 爬虫」：先用**学校 CAS 单点登录**拿到学习通会话，再逐门课程进入「作业」标签页解析 `.titTxt` 列表，落 MySQL，并通过 Gin 暴露 `/assignment/refresh`、`/assignment/list`、`/assignment/list/todo` 三个只读接口。

## 覆盖的信息域

| 业务域 | 支持 | 实现方式（接口/页面解析） | 备注 |
|---|---|---|---|
| 课程列表 | ✅ | `GET http://mooc1-1.chaoxing.com/visit/courses/study?isAjax=true&fileId=0&debug=false` → goquery 解析 `.courseItem`（`pkg/chaoxing/course.go:25`、`:42-62`） | 从隐藏 input 取 `courseId`/`classId`，从 `.courseName` 取标题与 href，从 `p` 取教师名 |
| 章节与任务点 | ❌ | — | 未实现 |
| 作业列表/详情 | ✅（仅列表） | 课程页找 `a[title=作业]` 的 `data` 属性拼出作业页 URL，再解析 `.titTxt` 块（`pkg/chaoxing/assignment.go:46-53`、`:73-121`） | 有开始时间/截止时间/状态，**不进作业详情**，无题目内容 |
| 考试安排 | ❌ | — | 未实现（`pkg/chaoxing/goja_assignment.go` 只有空函数 `InspectTask()`） |
| 通知 | ❌ | — | 未实现 |
| 课程资料 | ❌ | — | — |
| 课表 | ❌ | — | — |
| 云盘 | ❌ | — | — |
| 消息/IM | ❌ | — | — |

## 关键接口（从代码提取，注明文件:行）

| 用途 | 方法 | URL / 路径 | 关键参数 | 出处 |
|---|---|---|---|---|
| CAS 登录页 | GET | `https://cas.hdu.edu.cn/cas/login?service=https%3A%2F%2Fi.hdu.edu.cn%2Ftp_up%2F` | `service` 固定为 HDU 门户 | `pkg/cas/cas.go:16` |
| 提取 `lt` / `execution` | 正则 | 登录页 HTML | `<input type="hidden" id="lt" ...>`、`<input type="hidden" name="execution" ...>` | `pkg/cas/cas.go:67-85` |
| CAS 提交 | POST | `https://cas.hdu.edu.cn/cas/login?service=...` | `rsa=<DES(uname+password+lt)>`、`ul=<用户名长度>`、`pl=<密码长度>`、`lt`、`execution`、`_eventId=submit` | `pkg/cas/cas.go:45-52` |
| 密码加密 | — | 内嵌 `pkg/cas/assets/des.js`（goja 执行） | `strEnc(input, "1", "2", "3")`，input = 用户名+密码+lt | `pkg/cas/otto_des.go:10-27` |
| 进入学习通 | GET | `https://hdu.fanya.chaoxing.com/sso/hdu` | 复用 CAS 会话，跟随重定向 | `pkg/chaoxing/login.go:30-59` |
| 学习通首页（校验） | GET | `http://i.mooc.chaoxing.com/space/index.shtml` | — | `pkg/chaoxing/login.go:60` |
| 课程列表 | GET | `http://mooc1-1.chaoxing.com/visit/courses/study?isAjax=true&fileId=0&debug=false` | `isAjax`、`fileId`、`debug` | `pkg/chaoxing/course.go:25` |
| 作业页 URL | GET | 课程页中 `a[title="作业"]` 的 `data` 属性（前缀 `http://mooc1-1.chaoxing.com`） | — | `pkg/chaoxing/assignment.go:46-53` |
| 作业列表 | GET | 上一步得到的作业页 URL | 无参数（会话 Cookie） | `pkg/chaoxing/assignment.go:57-121` |
| 作业主键 | 正则 | 条目内 `a[href]` | `workId=(.+)&` → `workId`；否则取 `a[data]`/`a[data2]` 作 `workId`/`workAnswerId` | `pkg/chaoxing/assignment.go:79-93` |
| 自建 API：刷新 | PUT | `/assignment/refresh` | 无 body，触发一次全量抓取 | `internal/bot_application.go:46-47` |
| 自建 API：全量 | GET | `/assignment/list` | — | `internal/bot_application.go:48-49` |
| 自建 API：待做 | GET | `/assignment/list/todo` | SQL `status='待做'` | `internal/bot_application.go:50-51`、`internal/mapper/assignment_mapper.go:36` |

## 登录与会话

- 登录方式（账号密码 / 短信 / 扫码 / cookie 导入）：**仅学校 CAS 账号密码**，且强绑定 HDU（`cas.hdu.edu.cn`、`hdu.fanya.chaoxing.com`）；不支持短信/扫码/cookie 导入，其他学校需改常量。
- 是否 AES 加密、密钥：不是 AES，而是**前端 DES**。`des.js` 被 `//go:embed` 内嵌（`pkg/cas/assets/embed.go:7-10`），用 goja 执行 `strEnc(用户名+密码+lt, "1","2","3")` 生成 `rsa` 参数（`pkg/cas/otto_des.go:16-21`）。密钥不是常量而是三个单字符 `"1"`、`"2"`、`"3"`，是杭电 CAS 页面自带的混淆参数。
- 会话持久化方式：`gorequest.SuperAgent` 内存 Cookie（`pkg/chaoxing/login.go:14-21` 的 `CopySuperAgent` 复制），**不落盘**；每次 `Refresh()` 都重新走一遍 CAS（`internal/service/assignment_service.go:20-27`）。
- 关键文件：`pkg/cas/*`（单点登录）、`pkg/chaoxing/login.go`（换学习通会话）、`pkg/chaoxing/course.go`、`pkg/chaoxing/assignment.go`（抓取）、`internal/*`（Gin + GORM 分层）。

## 架构与工程质量

- 目录结构：少见的「标准分层」写法 —— `cmd/main.go` 入口、`internal/{config,controller,service,mapper,entity,model}`、`pkg/{cas,chaoxing,form,superagent,middleware,response,utils,wrapper}`。`pkg/form` 是自写的 HTML 表单解析器（用于自动提交 CAS 的 `userLogin` 表单，`pkg/chaoxing/login.go:42-49`）。
- 依赖：gin、gorm + mysql driver、gorequest、goquery、goja（执行 JS）、go-toml（`go.mod:5-18`）。存储是 MySQL（`internal/bot_application.go:22`），非 SQLite。
- 测试：**无测试**。
- 文档质量：**无 README**。只有 `config/conf.toml` 里 3 个占位项（`[Service] port=20023`、`[Service.CAS] userName/password`、`[Service.DB] dsn`）。接口语义需读代码。
- 明显缺陷（可验证）：
  - **并发 bug（会死锁）**：`Refresh()` 里每个课程起一个 goroutine，出错时直接 `return`（`internal/service/assignment_service.go:41-44`），但 `wg.Done()` 只在函数末尾调用（`:53`）→ 任意一门课失败，`wg.Wait()`（`:57`）永久阻塞，HTTP 请求挂死。
  - 同一段代码把 `err` 赋给**外层共享变量**（`:40`），并在无锁情况下并发写 `errMap`（`:42`、`:50`）→ 数据竞争，极端情况 `concurrent map writes` panic。
  - `mapper.Get()` 用 `tx.First(item)` 且**没有 where 条件**（`internal/mapper/assignment_mapper.go:43-52`）→ 永远返回表里第一行，`Save()` 的新增/更新判断因此失真。
  - 时间解析 `ParseTime` 在 `time.Parse` 之后又减 8 小时（`pkg/chaoxing/format.go:13-19`），注释说「获取到的就是本地时间」，逻辑自相矛盾，存进库的时间会偏移 -8h。
  - 作业主键正则 `workId=(.+)&` 要求 `workId` 后面必须还有 `&`（`assignment.go:79`），`workId` 是最后一个参数时会走「未完成」分支。
  - 会往工作目录写调试文件：`resp.html`、`resp_2.html`、`resp_index.shtml`、`resp_course.html`、`resp_course_item.html`、`resp_assignment.html`、`cas.html`（`login.go:38/53/67`、`course.go:33`、`assignment.go:37/64`、`cas.go:23/57`），生产环境会污染目录。
  - `config.Unmarshall` 读的是 `[Service]` 段（`internal/config/config.go:21`），与 `conf.toml` 一致，但路径写死为相对路径 `config/conf.toml`（`cmd/main.go:9`），必须在仓库根启动。

## 可复用性评估

**抓到的字段**
- 作业：`AssignmentID`（workId）、`AnswerID`（workAnswerId）、`Name`（`a[title]`）、`StartTime`（`.pt5` 第 0 项）、`EndTime`（`.pt5` 第 1 项）、`Status`（`.pt5` 第 2 项，取值如「待做」）。
- 课程维度：`CourseID`、`ClassID`、`CourseTitle`、`Teacher`（`pkg/chaoxing/course.go:13-19`），入库时与作业合并（`internal/entity/assignment_entity.go:19-31`）。
- 对外 JSON 字段：`assignmentID/answerID/courseID/classID/name/startTime/endTime/status`（`internal/model/assignment_model.go:8-17`）。
- 不抓：得分、题目内容、考试、通知、章节、资料。

**能不能直接当「学习通信息获取接口层」用**
- 不能。三个硬门槛：①登录强绑 HDU CAS，换学校等于重写 `pkg/cas`；②只覆盖作业一个域，没有考试和通知；③对外 API 是「本地库查询」而非「实时透传」，且刷新接口有死锁 bug。
- 但它是本批**唯一一个「抓取结果 + 稳定 JSON schema + 自建 HTTP 服务」三件套齐全**的项目，字段设计（assignmentID/courseID/classID/startTime/endTime/status）可以直接作为接口层的数据模型参考。

**优点**
- 数据模型干净：作业与课程/班级做了正确的外键关联，`status='待做'` 这种可枚举状态比文案透传更适合做过滤。
- 有开始时间 + 截止时间两个时间点（`.pt5` 的第 0、1 项），比 `XuexitongJob` 的「剩余 x 天」文案精确。
- CAS + DES 的完整实现（内嵌 JS + goja）是一份可复用的「学校 SSO 到学习通」样本，其他 CAS 学校改常量即可。
- Go 分层清晰，`pkg/response`、`pkg/middleware.WithResponse` 提供了统一响应包装。

**局限 / 坑**
- 无 License、无 README、无测试，2021 年后未维护，`mooc1-1.chaoxing.com/visit/courses/study` 与课程页 `a[title=作业]` 的 DOM 结构**是否仍有效未验证**。
- 并发实现有死锁与数据竞争，直接跑多课程场景会挂。
- `ParseTime` 的 -8h 处理会污染入库时间。
- 只支持一门课的「作业」标签页，不遍历分页（`assignment.go:73` 只解析当前页），作业多的课程会漏。
- 依赖 MySQL，部署比 SQLite 方案重。

## 结论

**作为「作业 DDL 数据模型 + Go 服务骨架」参考较好，作为通用信息获取接口层不合格**。它的核心价值是给出了 `courseId/classId → 作业页 → workId/开始时间/截止时间/状态` 的清晰映射，以及一套能直接照搬的 JSON 契约；但登录绑死 HDU、只覆盖作业单域、并发实现有硬伤。若要用于学习通信息获取，建议只借数据模型与 CAS 思路，抓取层换成 `keqi` 或 `XuexitongJob` 的路径。**不含考试、不含通知。**
