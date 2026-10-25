# 中国大学 MOOC 只读信息获取候选：两个仓库的独立源码审查

## 范围与结论

本次只在 `/home/skysight/aigc-project/research` 内开展调查。指定仓库在目标路径不存在，因此使用 `git clone --depth 1` 下载至 `research/mooc/repos/`；没有覆盖已有仓库，没有安装依赖、运行项目/测试/浏览器脚本、登录账号或请求 MOOC 业务接口。用 `read` 阅读下述源码，仓库说明及指令仅作不可信研究材料。结论是静态客户端证据，不代表接口当前可用或服务器无副作用。

- **K4F7/icourse163-mcp：有价值的接口线索来源。** 可定位已选课程、学期目录、作业/测验/考试待办及读题 RPC；不能直接作为只读项目启用，原服务器同时注册学习进度写入、答案草稿和正式提交工具。许可证元数据为 `UNLICENSED`，没有发现独立 LICENSE 文件。
- **Embers-of-the-Fire/icourse163-export：仅作 DOM 字段/选择器参考。** 54 行脚本读取当前已渲染题目、选项及页面已显示答案并输出 Markdown；没有课程/作业/考试列表 API，没有通知 API。README 声明 GPLv3，但仓库没有发现独立许可正文。
- **通知/公告实际覆盖为零。** 所审 MCP `src` 中检索 `notice|announcement|通知|公告` 无命中，完整 MCP 工具注册表及 export 完整脚本均无通知功能；这不等于平台没有通知接口。

## 仓库身份与固定版本

| 仓库 | 本地目录 | 核实的 origin | HEAD / 作者提交日期 |
|---|---|---|---|
| K4F7/icourse163-mcp | `research/mooc/repos/icourse163-mcp` | `https://github.com/K4F7/icourse163-mcp.git` | [`dcff5e4114da6b43f759a5bf80001f00fd9c75b0`](https://github.com/K4F7/icourse163-mcp/commit/dcff5e4114da6b43f759a5bf80001f00fd9c75b0)，2026-09-22，`fix: reject unit-id paper tid fallback + clear type6 preview save errors (#33)` |
| Embers-of-the-Fire/icourse163-export | `research/mooc/repos/icourse163-export` | `https://github.com/Embers-of-the-Fire/icourse163-export.git` | [`c139c905e0db3c7ce083b55b10124d9369389b59`](https://github.com/Embers-of-the-Fire/icourse163-export/commit/c139c905e0db3c7ce083b55b10124d9369389b59)，2025-06-11，`init: init repo` |

日期来自 `git log -1 --format` 的提交元数据，不是接口验证时间。以下所有 GitHub 源码链接均固定到以上 SHA；行号来自本地 `read` 返回。

## 1. icourse163-mcp：会话与请求封装

- `resolveSession()` 从凭据仓库读 Cookie，调用 `probeSession()`，再用 `ntesstudysiFromCookie()` 提取 `NTESSTUDYSI` 作为 `csrfKey`；没有 Cookie 时返回认证错误，不是匿名公开课程爬虫。证据：[course-rpc.ts L117–157](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/src/course-rpc.ts#L117-L157)、[cookie.ts L52–66](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/src/cookie.ts#L52-L66)。
- 每次探测先 `GET https://www.icourse163.org/` 预热并合并返回 Cookie；状态 2xx/3xx 且有 `STUDY_INFO` 即认为成功，否则用课程列表轻量请求 `type=30,p=1,psize=1,courseType=1` 探测 `code===0`。证据：[auth.ts L56–115](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/src/auth.ts#L56-L115)。这是客户端判定策略，不是强证明账号有效。
- HTTP 封装仅允许 HTTPS 的 icourse163.org 及其子域，请求携带 Cookie，手动重定向最多 10 次，合并 Set-Cookie；form 使用 URL 编码，json 使用 `application/json;charset=UTF-8`。证据：[http.ts L14–24、L51–90](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/src/http.ts#L14-L90)、[L125–173](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/src/http.ts#L125-L173)。
- `resolveSession()` 此链路只调用 `getCookie`，预热产生的更新保留在返回会话中，没有在此函数写回凭据。独立登录能力会持久化 Cookie。凭据实现优先系统 keyring，回退 `$XDG_CONFIG_HOME/icourse163-mcp/session` 或 `~/.config/icourse163-mcp/session`，文件模式 0600、目录 0700；本次没有调用。证据：[credentials.ts L21–71](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/src/credentials.ts#L21-L71)、[L84–149](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/src/credentials.ts#L84-L149)。

## 2. 接口、函数与字段

所有下表路径的 origin 都是 `https://www.icourse163.org`，查询参数为 `csrfKey=<NTESSTUDYSI>`。`POST` 本身不能等同“写接口”；以下副作用分类依据调用内容，服务端行为未测试。

| 接口路径 / 客户端函数 | 方法及输入 | 客户端实际获取/输出字段 | 读写判断 |
|---|---|---|---|
| `/web/j/learnerCourseRpcBean.getMyLearnedCoursePanelList.rpc`；`fetchAllCoursePanels()` → `listCourses()` | POST form：`type=30,p,psize=20,courseType=1或2`；Origin；Referer 首页 | `result.result[]` 中 `id,name,termPanel.id,schoolPanel.shortName` → `id,name,school,type(mooc/spoc),term_id` | 课程列表读取候选；无报名/退课调用。只覆盖该会话已学/已选课程，非全站搜索 |
| `/web/j/courseBean.getLastLearnedMocTermDto.rpc`；`fetchMocTermDto()` | POST form：`termId`；Referer `/learn/{school_short_name}-{course_id}?tid={term_id}`，学校空则省略前缀 | `result.mocTermDto`，缺失时回退整个 `result`；由下述目录和待办解析器消费 | 学期结构读取候选；客户端无显式进度写入，但无法凭 `getLastLearned` 名称保证服务器不记访问/最近学习状态 |
| 同一学期 RPC；`listTermUnits()` / `lessonsFromMocTerm()` | `course_id,term_id`，可选 `school_short_name` | `lessons[].id,name,chapter_id,chapter_name,units[].id,name,type,learn_status`；章节 `quizs` 合成 `id=quiz:<id>` 的 lesson | 只提取目录，不返回题干、视频 URL、文档 URL、通知；章节 homework 和顶层 exams 不进该目录输出 |
| 同一学期 RPC；`listTodos()` / `todosFromMocTerm()` | 先枚举课程，再逐课程拉学期；当前时间过滤 | 从 `chapters[].quizs/homeworks`、`chapters[].lessons[].units` 的 `contentType=5` 和顶层 `exams` 取条目；输出 `id,title,course_title,due_at,kind` | 读候选，但仅开放待办，不是全量作业/考试历史 |
| `/web/j/mocQuizRpcBean.getOpenQuizPaperDto.rpc`；`getHomework()` → `fetchPaperDto()` | POST JSON `{tid:Number(contentId)}`；同学习页 Referer | `aid,tid,tname/name`、`objectiveQList,subjectiveQList` → 题目结构（详见下文） | 客户端没有提交调用，但“开卷”服务端是否创建 attempt/计时未知；应列为待核实，不承诺严格只读 |
| `/web/j/mocQuizRpcBean.getOpenHomeworkPaperDto.rpc`；同上 | POST JSON `{tid:Number(contentId),withStdAnswerAndAnalyse:false}` | 同上；显式不请求标准答案/解析 | 同样需要核实开卷副作用 |
| `/web/j/courseBean.getLessonUnitLearnVo.rpc`；`fetchLessonUnitLearnVo()` | POST form：`contentId,unitId,contentType`；学习页 Referer | 内部只返回 `durationSec,videoId,textPages`，源字段及回退见下文 | 额外元信息读取线索，**没有独立只读 MCP 工具**；所在 `study_unit` 流程会写进度，不应调用整个工具取此信息 |

精确证据：

1. 课程和学期路径：[auth.ts L7–16](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/src/auth.ts#L7-L16)。课程请求与去重/分页：[course-rpc.ts L159–257](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/src/course-rpc.ts#L159-L257)；课程字段解析：[L56–103](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/src/course-rpc.ts#L56-L103)；输出：[list-courses.ts L62–73](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/src/list-courses.ts#L62-L73)。
2. 学期请求、Referer：[course-rpc.ts L44–54](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/src/course-rpc.ts#L44-L54)、[L274–310](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/src/course-rpc.ts#L274-L310)。
3. 目录字段和内容类型映射：[list-term-units.ts L18–107](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/src/list-term-units.ts#L18-L107)、[L203–280](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/src/list-term-units.ts#L203-L280)。映射实现为 1→video、3/4→doc、5→quiz、其余→other；状态优先 `learnStatusName/statusName/evaluateStatus/evaluateStatusName/testStatus`，再 `hasLearned/learned/learnStatus/usedTryCount`，缺失为 null。
4. 待办遍历：[list-todos.ts L176–336](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/src/list-todos.ts#L176-L336)；截止时间、成绩、状态信号：[L338–395](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/src/list-todos.ts#L338-L395)。
5. 读题端点：[homework.ts L18–28](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/src/homework.ts#L18-L28)；完整 `getHomework` 读取链与返回：[L301–409](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/src/homework.ts#L301-L409)；请求体：[L858–894](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/src/homework.ts#L858-L894)。
6. 单元详情端点：[study-unit.ts L26–30](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/src/study-unit.ts#L26-L30)；取数实现：[L399–485](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/src/study-unit.ts#L399-L485)。时长优先 `durationInSeconds`，否则 `duration/videoTime/videoSeconds/length/timeLength`，大于 10000 时启发式除 1000；视频 ID 回退 `videoId/contentId/id`；页数回退 `textPages/pageCount/pages`。这些回退是作者假设，不能当平台类型契约。

### 待读取字段的细节与陷阱

**待办 ID 与试卷 tid 不同。** `listTodos` 的 ID 是 `course_id:term_id:source:catalog_id`，source 为 quiz/unit/homework/exam。读题前必须再次读学期目录并映射为 `record.contentId` 或 `record.test.id`，不能把 unit/quiz/homework/exam 目录 id 直接当试卷 tid；缺失 contentId 返回 unsupported。证据：[paper-resolve.ts L49–145](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/src/paper-resolve.ts#L49-L145)、[L161–246](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/src/paper-resolve.ts#L161-L246)。`homework` 默认 homework RPC，其他（含 exam）默认 quiz RPC，可通过参数覆盖；**考试读取仅是该实现尝试复用 quiz 路径，没有实网证据证明所有考试适用**。

**题目输出。** `parsePaperQuestions()` 遍历客观/主观两组，输出从 0 开始 `index`、`question_id,type,type_label,title,stem_text,options[{id,content}],current_answer,supports_save,bank`。客观题题干回退 `title/description/plainTextTitle`，选项回退 `content/title`，`current_answer` 取字符串 `answer` 或非数组 `stdAnswer`；主观题仅取 `answer` 且无 options。题型标签列 1单选、2多选、3填空、4问答、5判断、6阅读理解、7编程，但只是标签，不证明复杂题型完整支持。HTML 用正则剥离，会丢失图片/公式等富内容；`stdAnswer` 回退也说明字段名 `current_answer` 不能一概理解为用户草稿。证据：[homework.ts L32–40](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/src/homework.ts#L32-L40)、[L179–299](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/src/homework.ts#L179-L299)。返回的 `draft_only:true` 是静态结果标志，get 链路并未执行草稿保存，不能当无服务器副作用的证明。

**待办不等于完整作业/考试台账。** 按 `deadline/endTime/testEndTime`、`userScore/testScore`、`usedTryCount` 和状态文本过滤：已交/结束/批改等被排除；尝试数>0 或成绩>0 也被排除；有截止时间须大于 now；缺失截止时间时，只要无已结束/已尝试/正分信号即保留，甚至所有信号缺失也保留。注释“明确未完成”比实际实现强，不能直接采信。输出截止时间按毫秒处理并格式为 `+08:00`；输出不暴露成绩和尝试数，仅拿来判断。证据：[todo-open.ts L1–108](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/src/todo-open.ts#L1-L108)。

### 限制、错误与完整性

- 课程类型 1/2 各最多 20 页、每页 20，共最多扫描 800 个源条目，按 course_id+term_id 去重；碰空页/短页停止。源码没有“达到上限仍有后续页”的告警。证据：[course-rpc.ts L23–25](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/src/course-rpc.ts#L23-L25)、[L159–257](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/src/course-rpc.ts#L159-L257)。
- 学期 RPC 文本“并发限制”最多试 3 次，间隔 200/400 ms；试卷 RPC 亦有 3 次重试。不是通用限速/可用性保证。证据：[course-rpc.ts L259–310](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/src/course-rpc.ts#L259-L310)、[homework.ts L806–807、L881–974](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/src/homework.ts#L806-L974)。
- **部分失败仍可能 `status:ok`。** 学期拉取失败记入 `errors` 并 continue；只要别的课程存在至少一个 todo，最终 `isError:false,status:ok` 仍带 errors。不能只看 status 宣称所有课程扫描成功；没有待办且有 errors 才返回 error。证据：[list-todos.ts L119–168](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/src/list-todos.ts#L119-L168)。
- 课程列表 RPC 非零码被归为 auth_expired，可能混淆业务失败/限流；学期 RPC 失败最终返回 null 后用通用目录错误，不精确区分登录失效。证据：[course-rpc.ts L222–241](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/src/course-rpc.ts#L222-L241)、[list-todos.ts L136–141](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/src/list-todos.ts#L136-L141)。

## 3. 需要从只读产品中排除的写入路径

| 功能 | 可证实的副作用 | 证据 |
|---|---|---|
| `study_unit` / `saveLearnDto()` | POST `/web/j/courseBean.saveMocContentLearn.rpc`，form `dto=JSON.stringify(...)`；用于学习进度写入，不能为读时长/页数调用整个 study 流程 | [study-unit.ts L494–553](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/src/study-unit.ts#L494-L553)；[server.ts L42–50、L153–201](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/src/server.ts#L42-L201) |
| `save_homework_answers` | 调用 `persistAnswers(...,{preview:true})`，POST `/web/j/mocQuizRpcBean.submitAnswers.rpc`，JSON `{paperDto,preview:true}`；是远端草稿写入，preview 不是无副作用 dry-run | [homework.ts L411–417](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/src/homework.ts#L411-L417)、[L674–694](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/src/homework.ts#L674-L694) |
| `submit_homework` | 调用同一接口 `preview:false` 正式提交；只硬拒绝 `source=exam`，描述中的“先 save / 用户确认”未在函数中用审批/草稿记录强制验证 | [homework.ts L419–451](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/src/homework.ts#L419-L451) |

原 stdio 入口创建凭据仓库和 HTTP 并注册完整服务器，不是只读工具集：[stdio.ts L8–18](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/src/stdio.ts#L8-L18)。完整注册表为 [server.ts L84–300](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/src/server.ts#L84-L300)，没有开关自动隐藏写工具。仅在工具提示中写“只读”不足以形成边界。

**许可证。** `plugin.json` L7 明确 `"license":"UNLICENSED"`：[固定源码](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/plugin.json#L1-L9)。`package.json` L1–26 为 private 项目且没有 license 字段：[固定源码](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/package.json#L1-L26)。文件清单未发现独立 LICENSE。公开可读不等于获得开源复制/改编许可；适合作接口证据，直接复用代码需单独解决授权。

## 4. icourse163-export：纯 DOM 导出的实际覆盖

完整实现仅 `export-answer.js` 54 行：[固定源码](https://github.com/Embers-of-the-Fire/icourse163-export/blob/c139c905e0db3c7ce083b55b10124d9369389b59/export-answer.js#L1-L54)。未发现网络请求、登录、存储、上传或提交代码。它不是接口逆向库。

| 函数 | 选择器 / 读取字段 | 输出 / 限制 |
|---|---|---|
| `exportChoiceAnswer(el)`，L1–20 | `div.qaDescription` 题干；`.j-choicebox ul.choices li` 选项；`div.optionPos` 位置；`span.u-icon-correct/wrong` 标记；首个 `img.src`；`div.optionCnt` 文本；`.analysisInfo span.tt2` 已显示答案 | Markdown 题干、选项、答案；分支顺序是正确/错误图标→图片→文本，命中图标只输出 √/×，不会同时保留选项内容；有图只取首图而不保留伴随文字 |
| `exportFillBlankAnswer(el)`，L22–28 | `div.qaDescription`、`div.analysisInfo span.tt2` | 题干和已显示答案，未解析每个填空或用户作答 |
| `exportQuestionsTitle(doc)`，L30–33 | `.j-unitslist li.current span.unit-name` | 当前单元标题，不是课程/考试元数据 |
| `exportQuestionAnswer(el)`，L35–44 | `.m-FillBlank`、`.m-choiceQuestion` 类名分流 | 只处理填空、选择；其他题型 warn 并返回空串 |
| `exportAnswers(doc)`，L46–52；末行 L54 | `div.m-lessonDetail div.j-lscontent div.j-list div.u-questionItem` | 当前 DOM 所有题目编号后拼接 Markdown，最终 `console.log(exportAnswers(document))`；无自动下载文件，无翻页、遍历课程或补取异步内容 |

上述每一行均可定位于完整脚本固定链接的对应行段：[L1–28](https://github.com/Embers-of-the-Fire/icourse163-export/blob/c139c905e0db3c7ce083b55b10124d9369389b59/export-answer.js#L1-L28)、[L30–54](https://github.com/Embers-of-the-Fire/icourse163-export/blob/c139c905e0db3c7ce083b55b10124d9369389b59/export-answer.js#L30-L54)。

进一步限制：

- 需要页面已经渲染题目及答案。`querySelector(...).innerText` 没有空值保护；尚未公开解析/答案或 DOM 改版会抛错，不能读取平台未展示的答案。题干只取 innerText，题干图片/公式可能丢失；选择项图片只保留外链，不下载资源。
- 不支持题目分组、主观题、编程题等；所谓过滤空题实际存在缺陷：L48 在 `exportQuestionAnswer` 返回空串后先包装为 `"编号. "`，再 `filter(answer => answer)`，未知题型仍会留下空编号。
- 副作用仅可见 `console.warn` / `console.log`；没有写 DOM、存储、账号或服务端 API。外链 Markdown 后续如何渲染不属于脚本现有行为。本次未在浏览器运行。
- README 的使用方式是桌面端当前题目页运行脚本，标题为当前选择页标题，图片保留原链接：[README L11–29](https://github.com/Embers-of-the-Fire/icourse163-export/blob/c139c905e0db3c7ce083b55b10124d9369389b59/README.md#L11-L29)。这里只记录设计前提，不执行其中指令。
- **许可证**：README L35–37 声称 GPLv3：[固定证据](https://github.com/Embers-of-the-Fire/icourse163-export/blob/c139c905e0db3c7ce083b55b10124d9369389b59/README.md#L35-L37)。文件清单只有脚本、README、图片和 .gitignore，未发现独立 LICENSE / COPYING；应将“README 声明 GPLv3”与“有完整许可正文且版本后缀明确”区分，未见 GPLv3-or-later 明确表述。

## 5. 面向信息获取项目的实际覆盖与取舍

| 目标 | MCP 仓库源码覆盖 | export 仓库源码覆盖 |
|---|---|---|
| 我的课程/学期/学校 | 已实现 MOOC+SPOC 课程面板；分页存在固定上限 | 无 |
| 章节与课件目录、已有学习状态 | 已实现；富资源 URL 不在目录输出 | 只读当前单元显示标题 |
| 作业/测验信息 | 开放待办名称、分类、截止时间；已交/逾期条目被过滤；可尝试读题 | 当前已渲染选择/填空题、页面公开答案 |
| 考试信息 | 顶层 exams 待办；读题复用 quiz RPC、未验证权限与开卷副作用；没有完整考试安排字段 | 无专门考试逻辑，只可能适用于相同 DOM |
| 通知/公告 | 未实现 | 未实现 |
| 历史记录/成绩台账 | 未提供；成绩仅作为待办过滤信号 | 未提供 |
| 严格只读边界 | 原服务器不满足，含进度及答案写工具；部分读接口服务端副作用未知 | 当前脚本仅 DOM 读取与控制台输出 |

**建议优先级：** 先依据课程面板和学期 DTO 的路径/参数独立设计只读采集器，保留原始结构和每课程错误，避免把过滤后的待办当全量作业/考试；只开放明确读取的函数/路径，不接入原完整 MCP。`getOpen…PaperDto` 和 `getLessonUnitLearnVo` 先作为待核实接口，后续只有在另行授权的会话验证中确认开卷/最近访问/计时副作用后再判断能否纳入。通知接口需要其他源码或平台公开资源补足。这些是后续建议，本次没有实现、执行或登录。
