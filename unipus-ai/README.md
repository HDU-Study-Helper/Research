# U校园 AI 版信息获取接口：开源项目调研

研究目标：https://uai.unipus.cn/ 。范围是课程、作业、考试、通知的内容与状态读取。所有新增材料位于本目录，未改动 research 下既有其他平台研究。

## 结论

**找到了可供抽取的课程与教材学习任务读取代码，但没有找到经源码核实、覆盖 AI 版独立作业、考试、通知的完整信息聚合项目。** 最适合参考的是 `Duster-Cule/UnipusHelperPro` 与 `Zzj-klwgxdz/UnipusAI` 的课程读取层；U听说进度与训练历史可参考 `K4F7/unipus-mcp`。

这些主要候选原用途包含自动作答或学习自动化，并非符合全部需求的纯只读 SDK。本研究只推荐其信息读取部分；没有执行项目入口、登录、作答、提交、刷时长，也没有使用真实账户验证在线接口。下文“已实现”表示源码存在请求及解析实现，不代表当前平台实时可用。

必须区分四类业务：教材目录内必修任务、教师独立发布作业、U听说训练、正式考试。它们不能因为都出现 task/paper/homework 字段而视为同一模块。课程讨论区也不是通知。

## 项目对照

| 项目及语言 | AI 版证据 | 可复用的信息能力 | 主要缺口 | 建议 |
|---|---|---|---|---|
| [Duster-Cule/UnipusHelperPro](https://github.com/Duster-Cule/UnipusHelperPro)，Java | 请求类明确使用 `uai.unipus.cn`，课程资源含 `bookType=uai` | 课程/班级/资源列表、教程目录、学习策略与期限、课程/单元完成状态 | 未见独立教师作业、考试、通知列表；任务期限解析疑有层级错误 | **课程接口清单首选参考**，仅抽取请求与响应模型 |
| [Zzj-klwgxdz/UnipusAI](https://github.com/Zzj-klwgxdz/UnipusAI)，Rust | 首页课程及书架 API 明确使用 `uai.unipus.cn` | 首页课程、书架回退、单元/教材任务、必修状态、通过状态、起止时间 | 未见独立教师作业、考试、通知；书架多班级信息可能丢失 | **教材任务及期限解析首选参考** |
| [K4F7/unipus-mcp](https://github.com/K4F7/unipus-mcp)，TypeScript | 定义 uai/ucloud/uadaptive；实现 U听说业务请求 | 听力/口语当前状态、每周完成数和目标、历史训练标题/出分状态；SSO/JWT 参考 | 不是课程信息聚合器；首页待办只有逆向笔记线索 | 作为 **U听说补充来源**，不直接部署完整 MCP |
| [Han-maker-wp/unipus-agent](https://github.com/Han-maker-wp/unipus-agent)，JavaScript/Python | 提取脚本明确指定 uai 课程页 | 已打开页面的课程卡片、当前单元教材任务标题/必修/完成状态 | 属于 DOM 提取，不是协议接口；未实现教师作业/考试/通知读取 API | 浏览器读取备选，DOM 改动会影响稳定性 |
| [wilinz/fuck_unipus_dart](https://github.com/wilinz/fuck_unipus_dart)，Dart | 课程入口为旧版 `u.unipus.cn`；考试为 `itestcloud.unipus.cn` | 旧版课程/共享内容接口、iTEST 考试列表读取 | 无足够证据证明 AI 门户适配 | **版本对照项**，不作为 AI 版现成方案 |

## 按需求评估

| 需求 | 本轮结果 | 证据边界 |
|---|---|---|
| 我的课程、课程名称、班级、教材资源 | 已找到真实请求与响应解析 | HelperPro、UnipusAI 直接使用 uai 域名 |
| 教材单元、任务名称、必修要求、学习期限和状态 | 已找到实现 | 主要来自课程策略与 ucontent 进度；不是独立教师作业 |
| 教师在“我的作业”独立发布的作业列表/详情/截止时间 | **未找到充分实现证据** | unipus-agent 文档明确区分这类作业，但主要处理教材单元任务 |
| AI 门户正式考试列表、时间安排与状态 | **未找到充分实现证据** | iTEST 考试列表是相关产品；ULS paper 是听说训练/定级，均不等价 |
| 通知标题、正文、时间、已读状态 | **未找到充分实现证据** | BBS 讨论不等于通知；首页 backlog/todolist 仅有文档线索 |

## 关键源码发现

1. **HelperPro 的接口层比较集中。** `UnipusRequest.java` 封装课程、资源详情、策略、教材目录与学习状态，响应模型位于 `web/response/`，适合建立只读方法白名单。`Task.java` 同时含作答流程，不宜直接启动整体程序。
2. **HelperPro 任务期限存在潜在解析错误。** `CourseDetail.java:100–104` 直接对 `leafs[nodeId]` 读取 `start_time/end_time`，而 `UnipusRequest.java:340–345` 的注释样例把它们置于 `leafs[nodeId].strategies`。若线上结构符合样例，该代码可能回退到默认起止时间。此为静态对照发现，尚未在线复现。不能直接依赖其界面显示的期限。
3. **UnipusAI 正确建模了嵌套策略。** `src/api/course.rs` 的 `LeafEntry.strategies` 与 `Strategies.start_time/end_time` 对应，`build_tasks` 生成教材任务。缺失时间被转换为 0，集成时应保留“未知”含义，避免显示 1970 年或把它视为无期限。
4. **UnipusAI 首页与书架不是完全等价。** `getHomeCourseListByStudent` 成功但列表为空时有书架读取路径（请求或业务失败会直接报错）；书架解析跳过过期组并去重，多班级数组只选第一项。需要全量课程/班级关系时必须另核实。
5. **unipus-mcp 的历史记录确为训练。** `getHistoryTrainingTasks` 返回 `paperTitle/taskId/scoreIsOut`，但按 `listen/speak` 分类，不能列作正式考试能力。`weekDoneTaskCount` 是完成数，`weekFrequency` 是目标，不应与总任务数字段混淆。
6. **端点在文档出现不代表实现。** unipus-mcp 的 `docs/cloud-api-map.md` 提及 `/api/home/statistics`、`/api/home/todolist`、`/api/home/backlog`，可作为后续核验线索，当前没有足够证据将其标成已实现作业或通知读取。统一 401 也不能证明猜测的具体子路径存在。

## 采用建议

若要继续开发信息聚合器，先以 HelperPro 的 uai 课程、策略及学习状态 API 为骨架，参考 UnipusAI 的教材任务数据模型和期限解析，再按需补入 U听说的周状态与历史记录。统一输出 `courses`、`textbook_tasks`、`listening_speaking_training`，对 `teacher_assignments`、`exams`、`notices` 保留“尚未接入”，不能用前三者代填。

需要补充的核心证据是：在用户本人授权的正常会话中，分别进入“我的作业”“考试”“通知”，记录实际读取请求的域名、方法、路径、分页、参数、业务成功码及脱敏响应，之后才能判断首页待办能否覆盖这些模块。这是后续验证建议，本轮未开展账户访问。

## 文件导航

- [接口清单与代码证据](02-接口与源码证据.md)：请求方法、路径、字段、认证及证据层级。
- [检索范围与复现记录](03-检索与复现.md)：检索方式、排除项、版本固定与复现步骤。
- `raw/github-repository-search.json`：GitHub 仓库搜索完整响应，仓库搜索不等于全站代码搜索。
- `raw/repository-revisions.json`：实际采集时间、源码 remote、完整提交 SHA 与提交时间；上游文件中的日期属于上游声明。
- `notes/collect_public_metadata.py`：公开 GitHub 检索与版本采集脚本。
- `repos/`：五个浅克隆源码，保留各项目原有许可证。本地仅作为研究快照，没有安装依赖或改写上游代码。
