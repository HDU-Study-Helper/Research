# 中国大学 MOOC 信息获取接口项目调研

调研时间：2026-10-25（工作环境时间，UTC+08:00）。目标：中国大学 MOOC `icourse163.org`，含 SPOC；关注课程、作业、考试、教师公告/通知的信息读取。初版依据公开源码静态审查；随后经用户授权完成官方扫码登录，并实测课程列表与有限课程 DTO，见 [只读 API 实测报告](live/TEST_REPORT.md)。

实测补充：MOOC/SPOC 课程列表首页均返回 code=0；`getLastLearnedMocTermDto` 使用表单 termId 与课程 Referer 成功返回目录。JSON termId 与首页 Referer 的初始组合曾返回 code=0 但无 result，因此不能只看成功码。普通样本读到 1 章、6 节、18 个单元及 1 条 quiz；SPOC 样本目录为空，完整作业、考试和公告覆盖仍未验收。下文的“本轮未实测”等原始描述指源码调研阶段，当前有限验证范围以实测报告为准。

## 结论

目前最值得优先研究的是 **[furina061006/MOOC_reminder](https://github.com/furina061006/MOOC_reminder)** 和 **[xxszyh/keqi](https://github.com/xxszyh/keqi)**：前者侧重浏览器内测验/作业/考试信息提取，后者有已选课分页及任务聚合。两者偏向“名称、截止、状态、可见分数、跳转链接”的待办信息，不能理解为完整题干、附件、试卷和教师公告采集。Keqi 引用过 MOOC_reminder，两者不是完全独立的协议验证。

**没有找到经本轮源码核实、能直接覆盖“课程 + 作业正文 + 考试信息 + 公告”的现成纯只读 SDK。** 课程和任务元数据已有较好的参考；完整题目读取需要审查开卷副作用；教师公告/系统通知尚有明确空缺。

[K4F7/icourse163-mcp](https://github.com/K4F7/icourse163-mcp) 提供较清晰的课程、目录、待办和读题 RPC 线索，但原服务器同时暴露学习进度、答案草稿和正式提交工具，且标为 UNLICENSED，**不能直接作为本需求的只读服务启用或默认复制代码**。`gweesin/MoocSpider` 默认流程确有报名及提交答案操作，排除主推荐。

## 候选总表

标记：**有**=本轮源码存在相应逻辑，不代表当前在线可用；**部分**=范围有限或有重要待核实条件；**无**=本轮未发现对应实现。

| 项目 | 课程 | 作业/测验 | 考试 | 公告/通知 | 建议与许可证 |
| --- | --- | --- | --- | --- | --- |
| [MOOC_reminder](https://github.com/furina061006/MOOC_reminder) | 课程页发现、学期 DTO | 有：任务标题/截止/得分/互评阶段等，非题干采集 | 部分：任务元数据；完成情况可能需人工确认 | 无平台公告；有本地截止提醒 | **优先研究**，浏览器扩展，MIT |
| [Keqi](https://github.com/xxszyh/keqi) | 有：MOOC/SPOC 已选课分页 | 有：名称/截止/状态/互评阶段，非题干采集 | 部分：从课程 DTO 提取任务 | 无平台公告；有本地截止提醒 | **优先研究**，Android/Windows 应用，MIT |
| [icourse163-mcp](https://github.com/K4F7/icourse163-mcp) | 有：已选课、章节单元 | 开放待办；有开卷读题 RPC 线索 | 开放待办；读题尝试复用 quiz RPC，未实测 | 无 | **仅取接口线索**；混合读写，UNLICENSED |
| [icourse163-export](https://github.com/Embers-of-the-Fire/icourse163-export) | 仅当前单元标题 | 当前页面已显示选择/填空题及答案→Markdown | 无专门考试模块 | 无 | DOM 导出参考，非 HTTP API；README 声明 GPLv3 |
| [Rhilip/cn-mooc-dl](https://github.com/Rhilip/cn-mooc-dl) | 有：历史课程元数据、目录、资源链接 | 无专门任务解析 | 仅内容类型历史线索 | 无 | 2017 年 DWR/资源参考，MIT，不能直接照搬整个流程 |
| [hello-youni/MOOC](https://github.com/hello-youni/MOOC) | 有：历史目录、视频/PDF 链接 | 无；homeworks 只是正则锚点 | 无专门模块 | 无 | 2017 年交叉参考，Apache-2.0 |
| [gweesin/MoocSpider](https://github.com/gweesin/MoocSpider) | 历史期次、目录 | 测验题目/作答 DTO | 历史期末试卷 DTO | 无 | **排除作为只读实现**：报名、新作答、提交链；未发现许可证 |

检索还发现 [Gitee Mooc_Downloader 镜像](https://gitee.com/shuaigechenli/Mooc_Downloader)，其 README 指向 [PyJun/Mooc_Downloader](https://github.com/PyJun/Mooc_Downloader)，主要覆盖视频/课件/字幕，且自述长期未更新。本轮仅核实 README，未将其提升为已核实作业/考试 API。[hduLib/hdu](https://github.com/hduLib/hdu) 的 README 中“中国大学 mooc”是未完成计划项，也不计入有效候选。

## 优先候选的具体价值

### 1. MOOC_reminder：任务读取与浏览器登录态复用

定位是 Chromium 扩展，复用用户在官方页面建立的登录态。源码主动请求 `getLastLearnedMocTermDto` / `getMocTermDto`，并可被动监听页面本身返回的课程及作业信息；提取课程、单元标识、任务标题、类型、截止、分数、互评阶段等，再生成本地提醒。

适合借鉴：课程 DOM 与 RPC 双来源、MOOC/SPOC 路由识别、提交/互评/成绩阶段区分、截止时间与任务身份处理。在已查看的业务请求链和相关关键字搜索中，没有发现报名、提交答案或播放进度上报调用。

限制：首次需进入课程页登记；SPOC 的路由 term 和源课程 activeTermId 可能要分别抓；字段不足时考试/互评完成状态需人工核对；缺少截止或可识别分数信号的节点可能被过滤。运行时后台包含 shared 解析器的副本，移植时需同时核对真实调用链，不能只读“纯函数”文件。

源码证据：[main.js#L350](https://github.com/furina061006/MOOC_reminder/blob/b64b85f7dc135f65cca352e49eb52f070818db3d/src/content/main.js#L350)、[icourse163-api.js#L232](https://github.com/furina061006/MOOC_reminder/blob/b64b85f7dc135f65cca352e49eb52f070818db3d/src/shared/icourse163-api.js#L232)。详见 [核实笔记](notes/reminder_and_keqi.md)。

### 2. Keqi：已选课分页与任务统一模型

Java 实现包含个人课程列表分页，区分 MOOC/SPOC，再逐期请求课程 DTO。状态识别缺乏证据时保留 unknown，部分请求失败时保留已获取数据并返回 partial。这些行为适合信息聚合服务。

可取得课程名、学校课程标识、termId、学习页 URL，以及任务名称、类型、截止、状态和互评阶段。它提供的是完整应用，不是独立 REST 服务；需要从中抽取协议和解析逻辑。没有试卷正文或教师公告模块。

源码证据：[MoocCourses.java#L11](https://github.com/xxszyh/keqi/blob/18aef738c878549b45efe57bd3419bd043b96280/mobile/src/com/keqi/reminder/MoocCourses.java#L11)、[MoocCatalog.java#L9](https://github.com/xxszyh/keqi/blob/18aef738c878549b45efe57bd3419bd043b96280/shared/core-java/com/keqi/reminder/MoocCatalog.java#L9)、[Collectors.java#L71](https://github.com/xxszyh/keqi/blob/18aef738c878549b45efe57bd3419bd043b96280/mobile/src/com/keqi/reminder/Collectors.java#L71)。

### 3. icourse163-mcp：结构清晰，但必须拆分能力

`list_courses`、`list_term_units`、`list_todos` 提供 Node/TypeScript 实现参考。`list_todos` 会过滤已交、已结束等项目，所以不能拿它充当全量作业历史；返回 status=ok 也可能同时携带部分课程错误。

`get_homework` 涉及 `getOpenQuizPaperDto` / `getOpenHomeworkPaperDto`，客户端读取题干、选项、已有答案等。**本轮没有验证这些“开卷”请求是否创建作答记录或启动计时**，考试读题也只是实现中尝试复用 quiz 路径，不能承诺所有考试适用。图片、公式等富内容还可能被 HTML 剥离损失。

同仓明确注册 `study_unit`、`save_homework_answers`、`submit_homework`。尤其 `preview=true` 是保存远端草稿，不是没有副作用的预览。原入口没有只读开关。对于本需求，适合作为接口行为证据；如要复制实现，应先解决许可与能力拆分。

源码证据：[course-rpc.ts#L159](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/src/course-rpc.ts#L159)、[homework.ts#L858](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/src/homework.ts#L858)、[server.ts#L84](https://github.com/K4F7/icourse163-mcp/blob/dcff5e4114da6b43f759a5bf80001f00fd9c75b0/src/server.ts#L84)。完整细节见 [独立核实笔记](notes/readonly_candidates.md)。

### 4. DOM 导出与历史下载器的用途

`icourse163-export` 只有 54 行导出脚本，读取当前页面已经显示的选择/填空题和答案，没有主动网络请求、课程遍历或翻页。适合验证已授权可见页面的 DOM 结构，不能称为接口库，也不能读取尚未展示的内容。

`cn-mooc-dl` 与 `hello-youni/MOOC` 可提供旧 DWR 的目录及视频/PDF 字段线索，但均为 2017 年代码。前者甚至在内容类型分支前对所有单元请求 LearnVo，后者包含空课程输入、硬编码会话。两者都不适合作为当前无需改造的任务采集方案。详情见 [历史候选笔记](notes/course_and_exam_candidates.md)。

## 接口线索总览

以下只记录已在源码观察到的调用，**不是官方接口文档或已实测可用承诺**。origin 默认 `https://www.icourse163.org`。当前项目常见鉴权为官方登录 Cookie，加 `NTESSTUDYSI` 对应的 `csrfKey`；必要时带同源 Referer。HTTP POST 在这些 RPC 中也用于查询，不能只按 GET/POST 分类读写。

| 目标 | 源码中观察到的路径 | 参数/返回线索 | 当前判断 |
| --- | --- | --- | --- |
| 已选课程 | `/web/j/learnerCourseRpcBean.getMyLearnedCoursePanelList.rpc` | form：type=30、p、psize、courseType=1/2；课程 id/name、termPanel.id、schoolPanel.shortName | 优先作为课程读取参考 |
| 学期/章节/任务 | `/web/j/courseBean.getLastLearnedMocTermDto.rpc` | JSON 或 form 的 termId，不同项目请求形式不同；mocTermDto、chapters、lessons、units、quizs、homeworks 等 | 优先作为结构读取参考；服务端是否记访问未实测 |
| 学期 DTO 回退 | `/web/j/courseBean.getMocTermDto.rpc` | form termId，可带 gatewayType=3；部分实现还尝试 JSON | 以实际响应为准，不能假设所有变体通用 |
| SPOC DTO 回退 | `/web/j/courseBean.getSpocTermDto.rpc`、旧 DWR 同名方法 | MOOC_reminder 后台的回退实现 | 有源码线索，未实测 |
| 作业信息响应监听 | 含 `getOpenHomeworkInfo.rpc` 的页面请求 | MOOC_reminder hook 被动截取响应 | 不是独立主动调用实现，不编造其请求契约 |
| 测验读题 | `/web/j/mocQuizRpcBean.getOpenQuizPaperDto.rpc` | JSON tid=内容 ID；返回试卷/题目 DTO | 待核实开卷/作答/计时副作用，不纳入严格只读默认路径 |
| 作业读题 | `/web/j/mocQuizRpcBean.getOpenHomeworkPaperDto.rpc` | JSON tid、withStdAnswerAndAnalyse=false | 同上 |
| 单元资源 | `/web/j/courseBean.getLessonUnitLearnVo.rpc` 或旧 DWR | contentId/unitId/contentType；旧实现取视频/PDF URL，新实现取时长/页数等 | 不等于进度写入，但访问副作用未知，避免批量触及考试单元 |
| 教师公告/通知 | **未定位到可推荐的已核实端点** | 不能用本地提醒替代 | 保留缺口，需独立验证 |

重要字段区分：courseId（课程）、termId（开课期次）、unitId/目录条目 id、contentId（内容）、aid（作答记录）不能混用。不同年代/节点的 `type` 与 `contentType` 枚举也不同：一些新任务解析器使用 2/3/6 区分测验/作业/考试；旧单元注释把文档标 3、考试标 5。不能跨结构建立全局固定映射。

## 排除与限制

- `gweesin/MoocSpider`：不是仅“写了提交函数但没用”。默认 main 进入 `startTermLearn` → 申请新 aid → `submitAnswers` → 取试卷的可达链；期末考试也可能纳入。另有执行远端响应 JS 和关闭 TLS 验证。保留克隆仅用于静态证据，不推荐执行。证据：[main.py#L274](https://github.com/gweesin/MoocSpider/blob/5a3c0fb4c51004f63df5b92389d7f5d3464d3a1d/main.py#L274)、[main.py#L359](https://github.com/gweesin/MoocSpider/blob/5a3c0fb4c51004f63df5b92389d7f5d3464d3a1d/main.py#L359)。
- `mooc_helper_nice`、`mooc-helper`、`GinsMooc` 等搜索结果以答案查询为主，未作为本轮信息聚合主方案推荐。
- 超星学习通 `DanMo661/Xuexitong-mcp` 等项目虽可查询课程/作业/考试/通知，但平台不同，不能填充中国大学 MOOC 的覆盖表。原 `research/repos/` 中这批材料保留原状。
- `MOOC_reminder`/Keqi 自述的测试或实机验证属于上游证据，不是本轮在线验收。公开可读也不等于具有代码复制许可。
- 本轮“未发现通知接口”只是有限检索的负面结果，不证明平台没有接口或其他项目不存在。检索方法与补充来源见 [SEARCH_LOG.md](SEARCH_LOG.md)。

## 后续落地建议

1. **先做只读元数据层**：参考 MIT 的 MOOC_reminder 与 Keqi，读取已选课程和学期 DTO，输出课程、作业/测验/考试任务、截止及来源链接。保留原字段、unknown 状态、每课程错误及本轮读取时间，避免把抓取失败解释为没有任务。
2. **题目正文单独验收**：优先考虑用户已经打开且获准查看的页面 DOM；开卷 RPC 与单元 LearnVo 在确认不会创建新作答、改变考试状态后再决定是否使用。完整图片、公式、附件还需单独处理。
3. **通知单独补齐**：针对官方课程公告页，用已授权会话核对 DOM 和请求，区分课程公告、讨论帖、系统消息；本轮不猜测端点。当前范围下先将通知能力明确标为未覆盖。
4. **不接入写操作**：本需求的实现不应暴露报名、进度写入、保存答案或提交接口。直接启动完整 MCP 或采题脚本会超出信息获取目标。

以上是后续实现建议，本轮已完成的是检索、克隆、源码核实和整理，没有开发或运行采集服务。

## 文件与版本管理

- 本报告：`research/mooc/REPORT.md`。
- 检索与排除记录：`research/mooc/SEARCH_LOG.md`。
- 可比候选表：`research/mooc/projects.csv`。
- 仓库与提交清单：`research/mooc/REPOSITORIES.md`。
- 源码证据：`research/mooc/notes/` 三份专题笔记。
- 新克隆：`research/mooc/repos/`；已有 Keqi 在 `research/repos/keqi/`。
- `research/README.md` 作为研究目录入口；原有超星材料不删除、不搬移、不覆盖。
