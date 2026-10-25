# MOOC Reminder 与 Keqi：只读任务信息采集核实

本轮仅静态阅读公开源码，没有运行扩展、安装依赖、登录账号或请求用户课程数据。

## furina061006/MOOC_reminder

- 仓库：https://github.com/furina061006/MOOC_reminder
- 已浅克隆：`research/mooc/repos/furina061006__MOOC_reminder/`
- HEAD：`b64b85f7dc135f65cca352e49eb52f070818db3d`；提交时间 `2026-10-21T04:28:44+08:00`，以 Git 记录为准。
- MIT，已读 LICENSE。
- 类型：Chromium Manifest V3 浏览器扩展，复用官方网页登录态，不是独立 REST SDK。
- 推荐用途：测验/作业/考试的列表、标题、截止、可见得分、互评阶段及来源链接；不等于题干/附件/公告采集。

### 源码证据

1. [src/shared/icourse163-api.js:24](https://github.com/furina061006/MOOC_reminder/blob/b64b85f7dc135f65cca352e49eb52f070818db3d/src/shared/icourse163-api.js#L24)：`getMocTermDto.rpc`；39–45 行构建 POST form，请求 `termId`、`gatewayType=3`；认证 token 对应 cookie `NTESSTUDYSI`（8–18 行）。POST 在这里用于查询，不能仅凭 HTTP 方法判断写入。
2. [src/content/main.js:311](https://github.com/furina061006/MOOC_reminder/blob/b64b85f7dc135f65cca352e49eb52f070818db3d/src/content/main.js#L311)：真实运行请求链；350–414 行首选 `getLastLearnedMocTermDto.rpc` JSON `termId`，回退 `getMocTermDto.rpc`、旧 DWR；335–340 行说明 SPOC 路由 term 与源 activeTermId 需要分别处理。
3. [src/content/xhr-hook-page.js:16](https://github.com/furina061006/MOOC_reminder/blob/b64b85f7dc135f65cca352e49eb52f070818db3d/src/content/xhr-hook-page.js#L16)：被动监听 `getLastLearnedMocTermDto`、`getMocTermDto`、`getOpenHomeworkInfo` 网页响应；57–89 行克隆读取响应。这不意味着扩展主动实现了每个被监听端点。
4. [src/shared/icourse163-api.js:232](https://github.com/furina061006/MOOC_reminder/blob/b64b85f7dc135f65cca352e49eb52f070818db3d/src/shared/icourse163-api.js#L232)：遍历 DTO；259–295 行从 node 或 node.test 读取截止/分数，类型 2=测验、3=作业、6=考试，识别 usedTryCount、互评阶段。
5. [src/shared/homework-model.js:44](https://github.com/furina061006/MOOC_reminder/blob/b64b85f7dc135f65cca352e49eb52f070818db3d/src/shared/homework-model.js#L44)：结构字段 uid/courseId/termId/chapterId/lessonId/homeworkId/title/type/courseName/schoolName/status/deadline/pageUrl/score/totalScore。
6. [src/background/service-worker.js:2408](https://github.com/furina061006/MOOC_reminder/blob/b64b85f7dc135f65cca352e49eb52f070818db3d/src/background/service-worker.js#L2408)：后台 RPC/DWR 请求；存在 `getSpocTermDto` 回退。运行时复制了部分 shared 解析逻辑，移植不能只看 shared 文件。

### 边界与限制

- 在已检视的 MOOC 业务请求链和关键字搜索中未发现 submitAnswers/startTermLearn/saveMocContentLearn 调用；仍不把静态核查表述为服务端绝无副作用。
- 首次需官方登录并进入课程页登记路由；SPOC 两种 term 不能相互替代。
- 考试和互评完成状态不能可靠自动确认；README 明确要求人工核对。
- 数据没有截止或可识别分数信号时可能被过滤；不能把空列表直接等同于无任务。
- 扩展提醒及 GitHub 更新通知是本地产生的信息，不是教师课程公告。
- 该项目只能称接口逆向的实现参考，而非官方支持的接口。

## xxszyh/keqi

- 仓库：https://github.com/xxszyh/keqi
- 本地已有：`research/repos/keqi/`，没有覆盖或重复拉取。
- HEAD：`18aef738c878549b45efe57bd3419bd043b96280`；提交时间 `2026-10-12T12:52:47+08:00`。
- MIT（README 与 GitHub API 元数据一致）；Java，Android + Windows 桌面应用。
- 公开 API 核实仓库存在：https://api.github.com/repos/xxszyh/keqi 。
- 是完整提醒应用，不是开箱即用 REST 服务；适合提取已有选课分页和 DTO 解析逻辑。

### 源码证据

1. [mobile/src/com/keqi/reminder/MoocCourses.java:11](https://github.com/xxszyh/keqi/blob/18aef738c878549b45efe57bd3419bd043b96280/mobile/src/com/keqi/reminder/MoocCourses.java#L11)：已选课 endpoint `learnerCourseRpcBean.getMyLearnedCoursePanelList.rpc`；cookie `NTESSTUDYSI` 提取。
2. [shared/core-java/com/keqi/reminder/MoocCatalog.java:9](https://github.com/xxszyh/keqi/blob/18aef738c878549b45efe57bd3419bd043b96280/shared/core-java/com/keqi/reminder/MoocCatalog.java#L9)：courseType 范围 1/2 分别分页、去重、返回部分失败；最多 100 页，兼容 `totlePageCount` 与 `totalPageCount`。
3. [desktop/jvm/com/keqi/reminder/Platforms.java:45](https://github.com/xxszyh/keqi/blob/18aef738c878549b45efe57bd3419bd043b96280/desktop/jvm/com/keqi/reminder/Platforms.java#L45)：课程请求参数 `type=30&p={page}&psize=8&courseType={scope}`。
4. [mobile/src/com/keqi/reminder/SyncEngine.java:76](https://github.com/xxszyh/keqi/blob/18aef738c878549b45efe57bd3419bd043b96280/mobile/src/com/keqi/reminder/SyncEngine.java#L76)：课程发现、JSON `getLastLearnedMocTermDto`、form `getMocTermDto` 回退；97 行调用任务解析，失败以 partial 保留。
5. [mobile/src/com/keqi/reminder/Collectors.java:16](https://github.com/xxszyh/keqi/blob/18aef738c878549b45efe57bd3419bd043b96280/mobile/src/com/keqi/reminder/Collectors.java#L16)：course key、termId、schoolCourseId、name、MOOC/SPOC URL。
6. 同文件 71–106 行：递归读取类型 2/3/6；截止字段、个人分数、usedTryCount、显式状态；缺证据保持 unknown；互评拆分阶段。不提供试卷正文读取，也没有公告端点。
7. [THIRD_PARTY.md:6](https://github.com/xxszyh/keqi/blob/18aef738c878549b45efe57bd3419bd043b96280/THIRD_PARTY.md#L6)：MOOC 逻辑参考 MOOC_reminder，二者不应算作两份完全独立的协议验证。

### 判断

适合课程清单 + 作业/考试待办聚合。Keqi 的 `LocalNotices` 属于本地提醒数据，不能据文件名推断支持平台通知。其项目自述的实机验证不等于本轮实测；本轮只核实源码。
