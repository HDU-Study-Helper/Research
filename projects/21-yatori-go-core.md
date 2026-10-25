# yatori-dev/yatori-go-core

> 仓库 183MB（其中 `utils/assets/` 占 147MB，为 OCR/onnx 模型资源），本卡片按要求**未遍历全仓库**：只读了 `README.md`、`go.mod`、`api/` 与 `que-core/`、`aggregation/`，并在 `api/xuexitong/`、`aggregation/xuexitong/` 内定向 grep。

| 项 | 内容 |
|---|---|
| 仓库地址 | https://github.com/yatori-dev/yatori-go-core |
| Star | 53（2026-10 抓取） |
| 主语言 | Go 1.24（`go.mod` 声明 `go 1.24.0`，README 写 1.23.4） |
| License | MIT（`Copyright (c) 2023 ChangBaiQi`） |
| 最近提交 | 2026-10-14（`update: 优化学习通和weban`） |
| 项目类型 | 多平台协议逆向**核心库**（超星/英华/学习公社/智慧树/WeLearn/ICVE 等），含大量写操作 |
| 与「信息获取」需求契合度 | ★★★★☆（超星只读能力最完整，尤其考试） |
| 代码规模 | 752 个文件 / 181 个 `.go` 文件 / 36,818 行 Go；其中 `api/` 19,835 行、`que-core/` 2,020 行、`aggregation/` 约 496KB；`api/xuexitong/` 23 个文件 8,092 行 |

## 一句话定位

一个**多平台网课协议的核心库**（被 Yatori 系列 GUI/CLI 引用），把「登录 → 课程 → 章节 → 任务点 → 视频/文档/讨论/作业/考试」抽象成 `api`（裸 HTTP）+ `aggregation`（业务编排）+ `que-core`（题库/AI 答题）三层，其超星实现**同时提供移动端 `mooc1-api` 与网页端 `mooc-ans` 两套通道**，是本批唯一覆盖「考试」全流程的仓库。

## 覆盖的信息域

| 业务域 | 支持 | 实现方式（接口/页面解析） | 备注 |
|---|---|---|---|
| 课程列表 | ✅ | GET `mooc1-api.chaoxing.com/mycourse/backclazzdata`（**JSON**），`aggregation` 层解析 `channelList` | 比网页端 HTML 解析稳定；`CourseCompleteStatusApi` 另给完成度 |
| 章节与任务点 | ✅ | 章节：GET `mooc1-api/gas/clazz?id=&personid=&fields=...&view=json`；任务点状态：POST `mooc1-api/job/myjobsnodesmap`；卡片：GET `mooc1-api/gas/knowledge?...&view=json` 或 GET `mooc1/mooc-ans/knowledge/cards` | `gas/*` 是超星开放平台风格 JSON 接口，比 HTML 更易用 |
| 作业列表/详情 | ✅ | **有独立列表接口**：GET `mooc1-api/work/task-list?courseId=&classId=&cpi=`（HTML）；详情走 `mooc1-api/android/mtaskmsgspecial` → `mooc-ans/work/phone/doHomeWork` / `mooc-ans/work/phone/work` | 本批唯一有「作业列表」的仓库 |
| 考试安排 | ✅ | **有独立列表接口**：GET `mooc1-api/mooc-ans/exam/phone/task-list?courseId=&classId=&cpi=`（HTML，解析 `ul.nav li` 的 `data` 属性得考试名/状态/剩余时间/taskrefId） | 本批唯一覆盖考试列表 + 答题 + 交卷 |
| 通知 | ❌ | 无 | grep 无 notice / 通知接口 |
| 课程资料 | 部分 | 文档任务点 `ananas/job/document`、阅读 `ananas/job/readv2`；`qingshuxuetang` 平台另有 `QsxtCourseMaterialsApi` | 超星侧无资料聚合 |
| 课表 | ❌ | 无 | — |
| 云盘 | ❌ | 无 | — |
| 消息/IM | ❌ | 无 | — |

## 关键接口（从代码提取，注明文件:行）

> 路径均相对 `repos/yatori-go-core/`。「用途」列前缀标注 **只读 / 写**。

### 认证与课程

| 用途 | 方法 | URL / 路径 | 关键参数 | 出处 |
|---|---|---|---|---|
| 【写】账密登录 | POST | `https://passport2.chaoxing.com/fanyalogin` | `fid=-1`、`uname=AES-CBC(手机号)`、`password=AES-CBC(密码)`、`refer=http%3A%2F%2Fi.mooc.chaoxing.com`、`t=true`、`forbidotherlogin=0`、`validate=`、`doubleFactorLogin=0`、`independentId=0`、`independentNameId=0` | `api/xuexitong/XueXiTongLoginApi.go:115` `LoginApi()`，URL `:152`，密钥 `KEY = "u2oh6Vu^HWe4_AES"` `:26` |
| 【只读】课程列表 | GET | `https://mooc1-api.chaoxing.com/mycourse/backclazzdata` | 仅需 cookie；UA 用移动端 `GetUA("mobile")` | `api/xuexitong/XueXiTongCourseApi.go:21` `CourseListApiContext()`，URL `:38` |
| 【只读】课程完成度 | GET | `https://mooc2-ans.chaoxing.com/mooc2-ans/mycourse/stu-job-info?clazzPersonStr=<clazzId_cpi 逗号串>` | `clazzPersonStr` 需二次 URLEncode | `api/xuexitong/XueXiTongCourseApi.go:74`，URL `:78` |
| 【只读】章节树 | GET | `https://mooc1-api.chaoxing.com/gas/clazz` | `id=<classKey>`、`personid=<cpi>`、`fields=id,bbsid,...,knowledge.fields(...)`、`view=json` | `api/xuexitong/XueXiTongChapterApi.go:26` `PullChapterContext()`，URL `:49` |
| 【只读】章节任务点状态 | POST | `https://mooc1-api.chaoxing.com/job/myjobsnodesmap` | form：`view=json`、`nodes=<id,id,...>`、`clazzid`、`time`、`userid`、`cpi`、`courseid` | `api/xuexitong/XueXiTongChapterApi.go:90`，URL `:125` |
| 【只读】任务点卡片（JSON 版） | GET | `https://mooc1-api.chaoxing.com/gas/knowledge` | `id=<knowledgeId>`、`courseid`、`fields=...,card.fields(...).contentcard(all)`、`view=json`、`token=4faa8662c59590c6f43ae9fe5b002b42`、`_time` | `api/xuexitong/XueXiTongChapterApi.go:167` `FetchChapterCords()`，URL `:193` |
| 【只读】任务点卡片（网页版，抠 mArg） | GET | `https://mooc1.chaoxing.com/mooc-ans/knowledge/cards` | `clazzid&courseid&knowledgeid&num=0&ut=s&cpi&v=2025-0424-1038-3&mooc2=1&isMicroCourse=false&editorPreview=0` | `api/xuexitong/XueXiTongChapterApi.go:237` `FetchChapterCords2()`，URL `:241` |
| 【写】进入章节前置调用 | GET | `https://mooc1.chaoxing.com/mooc-ans/mycourse/studentstudyAjax` | `courseId&clazzid&chapterId&cpi&verificationcode=&mooc2=1&toComputer=false&microTopicId=0` | `api/xuexitong/XueXiTongChapterApi.go:302` `EnterChapterForwardCallApi()`，URL `:306` |

### 作业 / 考试

| 用途 | 方法 | URL / 路径 | 关键参数 | 出处 |
|---|---|---|---|---|
| 【只读】作业列表 | GET | `https://mooc1-api.chaoxing.com/work/task-list?courseId=&classId=&cpi=` | UA 移动端 + `X-Requested-With: com.chaoxing.mobile` | `api/xuexitong/XueXiTongWorkApi.go:64` `PullWorkListHtmlApi()`，URL `:67`；解析 `aggregation/xuexitong/XuXiTongWorkAction.go:54` `PullWorkListAction()` |
| 【只读】进入作业页（含是否可提交信息） | GET | `https://mooc1-api.chaoxing.com/android/mtaskmsgspecial?taskrefId=&msgId=&courseId=&userId=&clazzId=&type=&enc_task=` | 会跟随重定向并保存最终 URL | `api/xuexitong/XueXiTongWorkApi.go:124` `PullWorkEnterInformHtmlApi()`，URL `:131` |
| 【只读】作业题目页 | GET | `https://mooc1-api.chaoxing.com/mooc-ans/work/phone/doHomeWork` / `.../work/phone/work` | `keyboardDisplayRequiresUserAction=1&courseId&workAnswerId&workId&knowledgeId&classId&oldWorkId&jobId&mooc=0&enc&cpi&originJobId` | `api/xuexitong/XueXiTongCardApi.go:512` `WorkFetch1Question()` URL `:554`；`:590` `WorkFetch2Question()` URL `:620` |
| 【只读】题目解析 | — | — | goquery 按题型分派：`singleWorkTurn`/`multipleWorkTurn`/`fillWorkTurn`/`trueOrFalseWorkTurn`/`shortAnswerWorkTurn`/`essayWorkTurn` | `aggregation/xuexitong/XuXiTongWorkAction.go:331` `HtmlWorkQuestionTurnEntity()`，各题型 `:471/:507/:544/:579/:616/:646` |
| 【写】作业提交/暂存 | POST | `https://mooc1-api.chaoxing.com/work/addStudentWorkNew` | form 由 `XXTWorkQuestionSubmitEntity` 组装 | `api/xuexitong/XueXiTongCardApi.go:655` `WorkCommit()`，URL `:677` |
| 【只读】考试列表 | GET | `https://mooc1-api.chaoxing.com/mooc-ans/exam/phone/task-list?courseId=&classId=&cpi=` | UA 用 `XXTEXAMUA`（`GetUA("mobile")` 或 iphone 备选） | `api/xuexitong/XueXiTongExamApi.go:59` `PullExamListHtmlApi()`，URL `:63`；解析 `aggregation/xuexitong/XueXiTongExamAction.go:84` `PullExamListAction()`（`doc.Find("ul.nav li")` 取 `data` 属性） |
| 【只读】进入考试页（含滑块验证码信息） | GET | `https://mooc1-api.chaoxing.com/exam-ans/android/mtaskmsgspecial?taskrefId=&msgId=&courseId=&userId=&clazzId=&type=&enc_task=` | 返回 html + 最终 URL | `api/xuexitong/XueXiTongExamApi.go:118` `PullExamEnterInformHtmlApi()`，URL `:123` |
| 【只读】考试试卷页 | GET | `api/xuexitong/XueXiTongExamApi.go:212` `PullExamPaperHtmlApi()`（参数 `courseId,classId,examId,source,examAnswerId,cpi,keyboardDisplayRequiresUserAction,imei,captchavalidate,jt`） | 另有 `PullExamListHtmlTwoApi` `:264`、`PullReDoExamPaperHtmlApi` `:309`、`PullReExamPaperHtmlApi` `:422` | 同文件 |
| 【只读】单题拉取 | GET | `api/xuexitong/XueXiTongExamApi.go:469` `PullExamQuestionApi()`（`courseId,classId,tId,id,cpi,remainTimeParam,enc,relationAnswerLastUpdateTime,index`） | — | 同文件 |
| 【写】考试答题/交卷 | POST | `api/xuexitong/XueXiTongExamApi.go:523` `SubmitExamAnswerApi()`（`tempSave` 控制暂存/交卷） | 含 `GetExamSignature(uid,qid,x,y)` `:677` 的位置签名 | 同文件 |
| 【写】重考 | POST | `api/xuexitong/XueXiTongExamApi.go:359` `StartReExamApi()` | — | 同文件 |

### 任务点执行 / 讨论

| 用途 | 方法 | URL / 路径 | 关键参数 | 出处 |
|---|---|---|---|---|
| 【只读】视频资源信息 | GET | `https://mooc1-api.chaoxing.com/ananas/status/<objectId>?k=&flag=normal` | 返回 `dtoken`/`duration`/`playTime` | `api/xuexitong/XueXiTongCardApi.go:110` `VideoDtoFetch()`，URL `:132` |
| 【写】视频进度上报（网页通道） | GET | `https://mooc1.chaoxing.com/mooc-ans/multimedia/log/a/<cpi>/<dtoken>` | `clazzId&playingTime&duration&clipTime&objectId&otherInfo&courseId&jobid&userid&isdrag&view=pc&enc&rt&videoFaceCaptureEnc&dtype=Video&_t&attDuration&attDurationEnc` | `api/xuexitong/XueXiTongCardApi.go:167` `VideoSubmitStudyTimeApi()`，URL `:176` |
| 【写】视频进度上报（手机通道） | GET | 同上但 `view=json` | 同上 | `api/xuexitong/XueXiTongCardApi.go:248` `VideoSubmitStudyTimePEApi()`，URL `:257` |
| 【写】音频进度上报 | GET | `https://mooc1-api.chaoxing.com/mooc-ans/multimedia/log` | `dtype=Audio&view=json` | `api/xuexitong/XueXiTongAudioApi.go:15` `AudioPhoneSubmitTimeApi()`，URL `:24` |
| 【写】文档任务点 | GET | `https://mooc1.chaoxing.com/ananas/job/document` | `jobid&knowledgeid&courseid&clazzid&jtoken` | `api/xuexitong/XueXiTongCardApi.go:713` `DocumentDtoReadingReport()`，URL `:740` |
| 【写】阅读任务点（网页） | GET | `https://mooc1-1.chaoxing.com/ananas/job/readv2` | `jobid&knowledgeid&courseid&clazzid&jtoken&checkMicroTopic=true&microTopicId=0&_dc` | `api/xuexitong/XueXiTongCardApi.go:836` `ReadV2PointWebReport()`，URL `:841` |
| 【写】阅读任务点（手机） | GET | `https://mooc1-api.chaoxing.com/ananas/job/readv2` | 同上 | `api/xuexitong/XueXiTongCardApi.go:897` `ReadV2PointPeReport()`，URL `:900` |
| 【只读】讨论区入口（bbsid/topic_uuid） | GET | `https://mooc1.chaoxing.com/mooc-ans/bbscircle/chapter?mtopicid=&jobid=&isPortal=&knowledgeid=&ut=&clazzId=&enc=&utenc=&courseid=&isJob=` | 从页面 `div#topicMainDiv` 的 `data` 属性取 groupweb replysList 链接 | `api/xuexitong/XueXiTongBBsApi.go:22` `PullBbsCircleIdApi()`，URL `:26` |
| 【只读】拉取 utEnc | GET | `https://mooc1.chaoxing.com/mooc-ans/mycourse/studentstudy?chapterId=&courseId=&clazzid=&enc=` | — | `api/xuexitong/XueXiTongBBsApi.go:80` `PullUtEnc()`，URL `:83` |
| 【只读】讨论帖列表 | GET | `https://groupweb.chaoxing.com/course/topic/v3/bbs/<bbsid>/<topic_uuid>/replysList?courseId=&classId=` | — | `api/xuexitong/XueXiTongBBsApi.go:142` `PullBbsInfoApi()`，URL `:147` |
| 【只读】手机端讨论详情 | GET | `https://groupyd.chaoxing.com/apis/topic/getTopic?_c_0_=&token=4faa8662c59590c6f43ae9fe5b002b42&_time=&inf_enc=` | 需 `InfEncSign`（`XueXiTongBBsApi.go:442`） | `api/xuexitong/XueXiTongBBsApi.go:248` `PullPhoneBbsDetailApi()`，URL `:266` |
| 【写】网页端发回复 | POST | `https://groupweb.chaoxing.com/pc/invitation/<topic_uuid>/addReplys` | — | `api/xuexitong/XueXiTongBBsApi.go:317` `AnswerBbsApi()`，URL `:321` |
| 【写】手机端发回复 | POST | `https://groupyd.chaoxing.com/apis/invitation/addReply?...&puid=&uuid=&topicUUID=&anonymous=0&inf_enc=` | — | `api/xuexitong/XueXiTongBBsApi.go:366` `AnswerPhoneBbsApi()`，URL `:392` |

## 登录与会话

- 登录方式（账号密码 / 短信 / 扫码 / cookie 导入）：**账密**（`LoginApi()`）+ **cookie 注入**（`XueXiTCookieLoginAction()`，`aggregation/xuexitong/XueXiTongLoginAction.go:32`）。**无短信、无扫码**。
- 是否 AES 加密、密钥：**AES-128-CBC，key = iv = `u2oh6Vu^HWe4_AES`，PKCS7 padding，Base64 输出**（`LoginApi()` `:115-139`，常量 `KEY` `:26`）。与 chaoxing-cli 完全一致，说明这是 2025+ 的有效版本（FxxkStar 的 DES 已过时）。
- 设备指纹伪装：`GetUA("mobile")`（`XueXiTongLoginApi.go:57`）拼接 `Dalvik`/`ChaoXingStudy_3_6.7.2_android_phone_10941_314` 风格 UA；`MobileUASign()`（`:90`）用 `md5("(schild:ipL$TkeiEmfy1gTXb2XHrdLN0a@7c^vu) (device:%s) Language/%s com.chaoxing.mobile/ChaoXingStudy_3_%s_android_phone_%s (@Kalimdor)_%s")` 生成 `schild` 签名；`IMEI = utils.TokenHex(16)`（`:40`）。
- 附加保活：`MonitorApi()` 定时打 `https://detect.chaoxing.com/api/monitor?version=&refer=&fid=&jsoncallback=jsonp<17位随机>&t=`（`XueXiTongLoginApi.go:205`，注释原文「学习通不知道用来干嘛的接口，但是每隔一段时间都会发送一次」）。
- 会话持久化方式：**库内不落盘**。`XueXiTUserCache` 结构体只持有内存 `cookies []*http.Cookie`（`XueXiTongLoginApi.go:38-48`），持久化交由上层 `config/`（viper + `Users` 配置）与 `global/` 完成；`GetCookies()/SetCookies()` 明确暴露给调用方自行保存。
- 关键文件：`api/xuexitong/XueXiTongLoginApi.go`（登录 + UA 签名）、`aggregation/xuexitong/XueXiTongLoginAction.go`（登录编排，含 `msg2` 错误解析）、`aggregation/xuexitong/captcha_retry.go`（图片/滑块验证码重试）、`api/xuexitong/captcha_tls.go`（utls Chrome 指纹，仅用于验证码请求）。

## 架构与工程质量

- 目录结构（README 自述 + 实读一致）：
  ```
  api/          各平台「裸协议」：只发请求、返回原始 string，不做结构体序列化
  aggregation/  业务编排：把 api 的 string 反序列化成结构体，串成登录/课程/章节/任务点/考试流程
  que-core/     题库与答题：qentity(统一题目模型) / qtype(19 种题型) /
                aiq(9 家 AI 供应商) / external(外部题库 API) / localq(SQLite 题库)
  models/       枚举（ctype.AiType、ctype.CardType）
  config/       viper 配置（Users/AiSetting/EmailInform/CoursesCustom）
  common/ global/ utils/ examples/
  ```
- **分层设计的实际效果**：`api/xuexitong/XueXiTongCourseApi.go:3-4` 顶部注释明确写了约束——「Api类文件主需要写最原始的接口请求和最后的json的string形式返回，不需要用结构体序列化。序列化和具体的功能实现请移步到Action代码文件中」。这条约束在代码里被严格遵守：`api/*` 只 `return string(body), nil`，结构体定义在 `aggregation/*Action.go`（如 `XueXiTCourse` 结构体在 `aggregation/xuexitong/XueXiTongCourseAction.go:19-35`）。
- `api/` 覆盖 15 个平台：`xuexitong`、`cela`、`cqie`、`enaea`、`gongxue`、`haiqikeji`、`icve`、`ketangx`、`mooc`、`qingshuxuetang`、`ttcdw`、`weiban`、`welearn`、`yinghua`、`zhihuishu`。
- 依赖：`goquery`（HTML）、`gojsonq`（JSON 取值）、`goja`（执行 JS 反爬脚本）、`gozxing`+`image`（验证码/滑块识别）、`onnxruntime_go`+`ddddocr-go`（OCR，对应 147MB 的 `utils/assets`）、`refraction-networking/utls`（TLS 指纹）、`gorm`+`sqlite`（本地题库）、`gomail`（通知）、`viper`（配置）。
- 测试：29 个 `*_test.go`，但**多为人工触发的集成测试**（`examples/xuexitong_test.go` 直接连真实账号）；只有少量纯单测：`api/xuexitong/request_boundary_test.go`、`security_transport_test.go`、`card_entity_test.go`、`aggregation/xuexitong/captcha_retry_test.go`、`XueXiTongCardAction_test.go`、`slider_detect_test.go`。
- 文档质量：README 很薄（只有目录说明 + 环境要求），真正文档在外部站点（`yatori-dev.github.io/yatori-docs`，README 标注「施工中」）。代码注释是中文，关键处有「不知道干嘛的接口」这类大白话备注，实用但不成体系。
- 工程亮点：`request_boundary.go` 统一做响应校验（`validateResponse`），把 HTTP 失败、业务失败、JSONP 业务失败（`cx_captcha_function({...})`）都归一成 `RemoteError`；`ValidateResponse` 对「请求过于频繁」「操作频繁，请稍后重试」都能识别（见 `request_boundary_test.go:15-45`）。

**que-core 的分层设计**（按要求单独说明）：

| 子包 | 职责 | 关键 API |
|---|---|---|
| `qentity/` | 统一题目模型：`Question{Md5,Type,Content,Options,Answers}`，`Md5 = md5(题型+题干)` 作题库主键 | `qentity.Question`、`ResultQuestion` |
| `qtype/` | 19 种题型枚举（单选/多选/填空/判断/简答/名词解释/论述/计算/分录/资料/连线/排序/完型/阅读/口语/听力/共用选项/测评/其它） | `qtype.QType` |
| `aiq/` | AI 答题供应商聚合：通义、ChatGLM、星火、豆包、OpenAI、DeepSeek、SiliconFlow、MetaAI、自定义 | `AggregationAIApi()`、`AICheck()` |
| `external/` | 外部题库 API：通用 `ApiQueRequest`、全能题库、SpaceX、JSON API | `ApiQueRequest()`、`QuanNengQueRequestApi()` |
| `localq/` | 本地 SQLite 题库（gorm），支持按 md5 / 题型+题干查答、写回答案 | `QuestionBackInit()`、`SelectAnswer()`、`InsertIfNot()` |
| `BankQuestion.go` | 统一入口 | `QuesBank.GetQuestionAnswers(queType, content, options)` |

即：`que-core` 与「信息获取」无关，是**答题求解**层（AI / 外部题库 / 本地题库三选一）。如果只做信息获取，**整个 `que-core/` 可以直接不用**。

## 可复用性评估

**优点**

- **超星只读接口覆盖最全，且是 JSON 优先**：`CourseListApi`（`backclazzdata`）、`PullChapter`（`gas/clazz`）、`FetchChapterCords`（`gas/knowledge`）、`FetchChapterPointStatus`（`job/myjobsnodesmap`）四个接口全是 JSON，参数含义在 `fields=` 里写得很清楚，比网页 HTML 解析稳定得多。
- **唯一覆盖「考试」的仓库**：`PullExamListHtmlApi`（考试列表）→ `PullExamEnterInformHtmlApi`（是否需滑块）→ `PullExamPaperHtmlApi`（试卷）→ `PullExamQuestionApi`（逐题）→ `SubmitExamAnswerApi`（暂存/交卷），另有重考分支。**其中前四步（列表/进入/试卷/单题）是纯只读**，做「考试安排 + 考试题目获取」可以直接复用。
- **唯一覆盖「作业列表」的仓库**：`work/task-list` 一次拿全课程作业，不必像 FxxkStar/chaoxing-cli 那样遍历章节卡片。
- **分层干净**：`api` 只返回 string、`aggregation` 负责解析，想复用哪个接口就 copy 那一个文件，不会被框架绑架。
- **移动端 + 网页端双通道**：同一个任务点同时提供 `mooc1-api`（手机）和 `mooc1/mooc-ans`（网页）两条路径，一条被风控可换另一条。
- **工程化最好**：统一的 `RemoteError` + 重试 + 验证码识别 + utls 指纹，是本批唯一有生产级错误处理的仓库。

**局限 / 坑**

- **必须避开的部分**：`VideoSubmitStudyTimeApi`/`VideoSubmitStudyTimePEApi`/`AudioPhoneSubmitTimeApi`（视频音频进度上报）、`DocumentDtoReadingReport`/`ReadV2PointWebReport`/`ReadV2PointPeReport`/`HyperlinkDtoCompleteReport`（任务点完成上报）、`LiveCreateRelationAction`/`LiveSaveTimePcReport`（直播上报）、`WorkCommit`/`SubmitWorkAnswerApi`（作业提交）、`SubmitExamAnswerApi`/`StartReExamApi`（考试交卷/重考）、`AnswerBbsApi`/`AnswerPhoneBbsApi`（讨论发帖）、`EnterChapterForwardCallApi`（进章节上报）、`StartAIWorkAction`/`AIAnswer`/`ExternalAnswer`（AI 代答）、`GetFaceUpLoadToken`/`UploadFaceImageApi`/`PassFaceQr*`（人脸识别绕过）—— 全部是写操作或作弊路径。
- **无通知、无课表、无云盘、无 IM**：四块空白。
- **183MB 体积**：147MB 是 `utils/assets` 的 OCR/onnx 模型。只做信息获取的话**整个 `utils/assets` 可删**，但要小心 `utils` 包的初始化依赖。
- **库不落盘**：cookie 持久化要自己实现；`XueXiTUserCache` 只有内存态。
- **中文注释 + 中文日志 + 无 API 文档**：上手需读代码；README 指向的外部文档站标注「施工中」。
- **强依赖设备指纹**：`GetUA("mobile")` + `MobileUASign` 的 `schild` 是硬编码魔改串（`ipL$TkeiEmfy1gTXb2XHrdLN0a@7c^vu`），超星若换签名规则需整体重算。
- **29 个测试多为真实账号集成测试**，不能当作回归保障。

## 结论

**信息获取优先复用它，写操作全部剔除。** 推荐复用的只读集合：`CourseListApi`、`CourseCompleteStatusApi`、`PullChapter`、`FetchChapterPointStatus`、`FetchChapterCords`（JSON 版任务点）、`VideoDtoFetch`、`PullExamListHtmlApi` + `PullExamEnterInformHtmlApi` + `PullExamPaperHtmlApi` + `PullExamQuestionApi`（考试四步）、`PullWorkListHtmlApi`、`PullBbsCircleIdApi` + `PullBbsInfoApi`（讨论）。这套组合能填上 FxxkStar 与 chaoxing-cli 共同的空白——**考试安排**与**作业列表**。`que-core/` 与 `*Report*`/`*Commit*`/`*Submit*`/`*Answer*`/`Face*` 系列必须避开。
