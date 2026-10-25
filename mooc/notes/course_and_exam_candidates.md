# 中国大学 MOOC 课程与考试接口候选源码核实

本笔记独立核实 `hello-youni/MOOC`、`Rhilip/cn-mooc-dl`、`gweesin/MoocSpider`。范围是 icourse163.org 的课程、作业、考试、通知信息获取接口线索，不是刷课或代考。仅浅克隆并静态阅读源码、README 和许可证；未安装依赖、运行第三方 Python/JavaScript、执行远端说明、登录账号或请求 MOOC 业务接口。网络源码均按不可信数据处理。下述“实际调用”指源码具有可达调用链，不表示本次执行了调用。

## 结论与排序

| 仓库 | 推荐程度 | 可以证明的用途 | 不足／排除理由 |
| --- | --- | --- | --- |
| Rhilip/cn-mooc-dl | 首选历史课程目录参考，不能直接部署 | termId 解析、课程元数据、章节目录、单元内容、内容类型映射；有会话 Cookie 接入 | 2017 年实现；没有作业详情、考试时间／状态、通知接口；单元详情请求对所有 contentType 发出，不能据方法名断言无副作用 |
| hello-youni/MOOC | 次选、交叉核对 CourseBean 历史形态 | getMocTermDto 目录与视频／PDF 单元详情 | 2017 年；课程输入被置空、会话及批次硬编码、正则脆弱；`homeworks` 只是匹配锚点，没有作业数据提取 |
| gweesin/MoocSpider | 排除作为只读采集实现；仅保留静态接口旁证 | 课程历史期次、测验／期末考试 ID、已作答记录与试卷 DTO 名称 | 默认调用链自动参与课程、申请新作答并提交答案；执行远端返回 JS；关闭 TLS 验证；未发现许可证 |

这三个仓库均不能完整覆盖“课程／作业／考试／通知”。没有发现通知获取实现；没有专门作业详情接口；考试方面最具体的来源包含强副作用，不能直接复用。任何当前可用性、课程权限、考试开始／截止状态及字段完整性仍须后续在授权环境独立核实。

## 仓库与固定版本

新仓库只在不存在时克隆到 `research/mooc/repos/`；没有覆盖已有目录。commit 使用 `git log -1` 获取；日期为提交日期，不是接口测试日期。浅克隆无法据此判断完整开发历史。

| 仓库／本地目录 | 本次 HEAD commit | 提交日期 | 许可证证据 |
| --- | --- | --- | --- |
| [hello-youni/MOOC](https://github.com/hello-youni/MOOC)／`hello-youni__MOOC` | `1bc3776c6bdddd2df66bfa858fac1e413ec2fce5` | 2017-05-05 +08:00 | [LICENSE:1–3](https://github.com/hello-youni/MOOC/blob/1bc3776c6bdddd2df66bfa858fac1e413ec2fce5/LICENSE#L1-L3)：Apache-2.0，文件含模板版权占位符；分发仍须遵守许可证保留及修改标记等条件 |
| [Rhilip/cn-mooc-dl](https://github.com/Rhilip/cn-mooc-dl)／`Rhilip__cn-mooc-dl` | `dfe89336c48dd818256508d706f89a54718454fc` | 2017-04-19 +08:00 | [LICENSE:1–13](https://github.com/Rhilip/cn-mooc-dl/blob/dfe89336c48dd818256508d706f89a54718454fc/LICENSE#L1-L13)：MIT，Copyright (c) 2017 Rhilip |
| [gweesin/MoocSpider](https://github.com/gweesin/MoocSpider)／`gweesin__MoocSpider` | `5a3c0fb4c51004f63df5b92389d7f5d3464d3a1d` | 2020-03-14 +08:00 | 本次 commit 的 `git ls-files` 仅列 `.gitignore`、README.md、convertData2Csv.py、cookie.py、main.py、util.py；README 亦无授权条款。未发现许可证，不应推定可复制分发 |

## 1. hello-youni/MOOC

[README:1–9](https://github.com/hello-youni/MOOC/blob/1bc3776c6bdddd2df66bfa858fac1e413ec2fce5/README.md#L1-L9) 自述为视频链接与文档爬虫，源码与此一致。

| 源码位置（commit 固定链接） | 实际请求／入参 | 源码消费的字段与意义 |
| --- | --- | --- |
| [main.py:7–14](https://github.com/hello-youni/MOOC/blob/1bc3776c6bdddd2df66bfa858fac1e413ec2fce5/main.py#L7-L14) | GET `http://www.icourse163.org/learn/{course}` | 正则 `id:(\d+),`；本地命名 course_id_number，实际作为 getMocTermDto 的首参；不能据变量名确认它是 courseId 而非 termId |
| [main.py:17–51](https://github.com/hello-youni/MOOC/blob/1bc3776c6bdddd2df66bfa858fac1e413ec2fce5/main.py#L17-L51)、[106–107](https://github.com/hello-youni/MOOC/blob/1bc3776c6bdddd2df66bfa858fac1e413ec2fce5/main.py#L106-L107) | POST `/dwr/call/plaincall/CourseBean.getMocTermDto.dwr`；DWR `c0-param0=number:{页面id}`、param1=number:1、param2=boolean:true | 目录关联 `id/name/chapterId/lessonId`；资源 `contentId/contentType/id/name`，仅处理视频 type=1、文档 type=3；`homeworks` 在第36行只是章节匹配锚点 |
| [main.py:68–102](https://github.com/hello-youni/MOOC/blob/1bc3776c6bdddd2df66bfa858fac1e413ec2fce5/main.py#L68-L102) | POST `/dwr/call/plaincall/CourseBean.getLessonUnitLearnVo.dwr`；依次 contentId、contentType、0、单元 id；DWR number 类型 | 视频 `mp4ShdUrl`，文档 `textOrigUrl`；后者另 GET 下载；写 Links.txt、Rename.bat、TOC.txt 与 PDFs |

限制与副作用：

- [main.py:9–11](https://github.com/hello-youni/MOOC/blob/1bc3776c6bdddd2df66bfa858fac1e413ec2fce5/main.py#L9-L11) 把用户输入注释掉并设 `course=''`；不能把该 HEAD 当开箱可运行样例。
- [main.py:20–29](https://github.com/hello-youni/MOOC/blob/1bc3776c6bdddd2df66bfa858fac1e413ec2fce5/main.py#L20-L29)、[74–85](https://github.com/hello-youni/MOOC/blob/1bc3776c6bdddd2df66bfa858fac1e413ec2fce5/main.py#L74-L85) 的 scriptSessionId、batchId、httpSessionId 为历史硬编码；未实现 Cookie 登录。不能从旧代码无 Cookie 请求推导今天无需认证。
- 全部业务请求为旧 HTTP 地址，返回按 DWR 文本正则解析、unicode_escape 解码；字段顺序和格式变化即可能失效。
- main.py 全文未发现提交答案、开始考试、报名或学习心跳／时长上报；但服务端 getLessonUnitLearnVo 是否更新最后学习记录不能单凭静态代码排除。没有作业详情／通知接口。

## 2. Rhilip/cn-mooc-dl

[README:27–41](https://github.com/Rhilip/cn-mooc-dl/blob/dfe89336c48dd818256508d706f89a54718454fc/README.md#L27-L41) 明示中国大学 MOOC 下载视频、文档、字幕，测试环境 Python 3.6、Chrome 56；README 第7行还标记 Wiki Out Of Date。这些都是历史信号，不是当前可用性保证。

| 源码位置（commit 固定链接） | 实际请求／入参 | 字段／用途 |
| --- | --- | --- |
| [icourse163-dl.py:10–49](https://github.com/Rhilip/cn-mooc-dl/blob/dfe89336c48dd818256508d706f89a54718454fc/icourse163-dl.py#L10-L49) | GET `http://www.icourse163.org/course/{id}#/info`（fragment 不发送给服务器） | URL 的 `?tid=` 优先，否则从嵌入 script 的 `termId` 取默认期次；标题拆课程名／学校、h3 取教师、封面 `j-courseImg`；依赖旧 HTML |
| [icourse163-dl.py:55–79](https://github.com/Rhilip/cn-mooc-dl/blob/dfe89336c48dd818256508d706f89a54718454fc/icourse163-dl.py#L55-L79) | POST `/dwr/call/plaincall/CourseBean.getLessonUnitPreviewVo.dwr`；param0=介绍视频 videoId，param1=1（该源码未显式写 number: 前缀） | mp4ShdUrl／mp4HdUrl／mp4SdUrl 介绍视频 |
| [icourse163-dl.py:84–111](https://github.com/Rhilip/cn-mooc-dl/blob/dfe89336c48dd818256508d706f89a54718454fc/icourse163-dl.py#L84-L111) | POST `/dwr/call/plaincall/CourseBean.getLastLearnedMocTermDto.dwr`；param0=term_id；httpSessionId 来自 Cookie NTESSTUDYSI | 周／章 `lessons/name/chapterId`、单元 `anchorQuestions/contentId/contentType/id/name` |
| [icourse163-dl.py:129–194](https://github.com/Rhilip/cn-mooc-dl/blob/dfe89336c48dd818256508d706f89a54718454fc/icourse163-dl.py#L129-L194) | POST `/dwr/call/plaincall/CourseBean.getLessonUnitLearnVo.dwr`；contentId、contentType、0、单元 id | mp4 三档 URL、字幕 name/url、PDF textOrigUrl；154行注释映射 1视频、2测验、3文档、4富文本、5考试、6讨论，属作者的历史分类说明 |

认证与副作用核实：

- [model/login.py:20–43](https://github.com/Rhilip/cn-mooc-dl/blob/dfe89336c48dd818256508d706f89a54718454fc/model/login.py#L20-L43) 使用已有 Cookie 更新 requests.Session；icourse163 的 Account 分支明确抛出 `Not allow`。xuetangx 的账户登录 POST 是另一站点，不能误认为 icourse163 登录实现。
- 未发现 icourse163 提交答案、开始考试、报名或播放进度上报。`model/download.py` 的 progressbar 是本地下载进度，不是学习时长。其 [197–224行](https://github.com/Rhilip/cn-mooc-dl/blob/dfe89336c48dd818256508d706f89a54718454fc/model/download.py#L197-L224) POST 目标是本地 aria2 JSON-RPC，不是 MOOC 提交接口。
- **单元请求发生在 contentType 分支之前**（137–154行）；即使后续只导出视频／文档，原脚本仍会对目录内 type 2／5 等发出 getLessonUnitLearnVo。研究只读元数据时应停在目录 DTO，不照搬整个 main；不能据 `get` 命名确认平台不会标记访问或改变考试状态。
- 没有针对作业、考试开放时间／截止时间／完成状态、通知的解析器；contentType=5 的注释不能证明支持考试信息采集。老域名 HTTP、NTESSTUDYSI、DWR 参数序列化与正则均需重新核对。

## 3. gweesin/MoocSpider

该项目最有价值的是确认历史 `MocQuizBean` 与测验 ID 关系，最需要排除的是默认流程具有写操作。[README:3–5](https://github.com/gweesin/MoocSpider/blob/5a3c0fb4c51004f63df5b92389d7f5d3464d3a1d/README.md#L3-L5) 的学习用途声明不能替代代码副作用核实。

以下端点统一位于 `https://www.icourse163.org/dwr/call/plaincall/`，请求为 DWR text/plain，带 Cookie 与 NTESSTUDYSI 对应的 httpSessionId。

| 固定源码位置 | 接口与字段证据 | 信息／风险判断 |
| --- | --- | --- |
| [main.py:332–357](https://github.com/gweesin/MoocSpider/blob/5a3c0fb4c51004f63df5b92389d7f5d3464d3a1d/main.py#L332-L357) | GET `/course/{course_id}`；解析 `window.termInfoList` 的 id 和 `window.courseDto.name` | 历史开课期次 ID 列表、课程名；course_id 示例是学校缩写加数字，不能与 termId 混用 |
| [main.py:195–254](https://github.com/gweesin/MoocSpider/blob/5a3c0fb4c51004f63df5b92389d7f5d3464d3a1d/main.py#L195-L254) | `CourseBean.getLastLearnedMocTermDto.dwr`，param0=number:tid；读取 `s0.chapters[].quizs[].contentId` 和 `objectTestId` | 目录内测验 ID 和期末考试 ID；作者统称 chapter_number，但此处取的是 quiz.contentId；不能误当普通章 ID。函数注释的“课程号 tid”实际是开课期次 ID。243行 None 判断也有潜在异常 |
| [main.py:126–155](https://github.com/gweesin/MoocSpider/blob/5a3c0fb4c51004f63df5b92389d7f5d3464d3a1d/main.py#L126-L155) | `MocQuizBean.getQuizInfo.dwr`；param0=number:chapter_number、param1=null:null、param2=boolean:false；正则提取 aid | 作者按“已做过的测验”记录列表消费；不能证明 aid 一定都是已完成或接口完全只读 |
| [main.py:30–97](https://github.com/gweesin/MoocSpider/blob/5a3c0fb4c51004f63df5b92389d7f5d3464d3a1d/main.py#L30-L97) | `MocQuizBean.getQuizPaperDto.dwr`；param0=string:测验／考试内容 ID、param1=number:已有 aid、param2=boolean:true；消费 objectiveQList、title/plainTextTitle、optionDtos[].content | 已有作答试卷 DTO；该仓库的用途包括题目和答案提取，不是单纯考试时间／待办元数据 |
| [main.py:99–124](https://github.com/gweesin/MoocSpider/blob/5a3c0fb4c51004f63df5b92389d7f5d3464d3a1d/main.py#L99-L124) | 同一 `getQuizPaperDto`，但 param1=number:0、param2=boolean:false，读取返回 aid | 作者称“获取自己未做过的测验号”；结合后续提交逻辑可见其用于新作答／新试卷流程。是否服务端记录开始时间未实测，不能当普通 GET 语义或安全预览 |
| [main.py:157–193](https://github.com/gweesin/MoocSpider/blob/5a3c0fb4c51004f63df5b92389d7f5d3464d3a1d/main.py#L157-L193) | `MocQuizBean.submitAnswers.dwr`；构造 DTO 并实际 requests.post；not_auth 转 Cookie 过期错误 | 明确提交操作，必须从信息获取实现排除；不是仅声明了函数名 |
| [main.py:359–386](https://github.com/gweesin/MoocSpider/blob/5a3c0fb4c51004f63df5b92389d7f5d3464d3a1d/main.py#L359-L386) | `CourseBean.startTermLearn.dwr`；param0=string:tid、param1=null:null；每一期先调用再采题 | 明确参与／开始课程学习操作；不是单独命名为 startExam 的考试接口，但属于账户状态写入 |

### 实际可达的提交链及开始考试判断

[main.py:274–293](https://github.com/gweesin/MoocSpider/blob/5a3c0fb4c51004f63df5b92389d7f5d3464d3a1d/main.py#L274-L293) 的循环顺序是 `get_new_quiz_number` → `submit_quiz_answer` → `get_quiz_paper_dto` → 数据库存储；[376–386](https://github.com/gweesin/MoocSpider/blob/5a3c0fb4c51004f63df5b92389d7f5d3464d3a1d/main.py#L376-L386) 逐期开课并调用此流程；[417–420](https://github.com/gweesin/MoocSpider/blob/5a3c0fb4c51004f63df5b92389d7f5d3464d3a1d/main.py#L417-L420) 的主入口有两条未注释调用，因此直接运行会进入写操作链。

期末考试 `objectTestId` 被加入同一个 chapter_number_list，因此新试卷申请／提交流程并没有排除期末考试。源码没有独立 `startExam` 调用证据，但 `getQuizPaperDto(id,0,false)` 申请作答是否启动计时无法排除，不能把它作为只读获取试卷的办法。未发现视频心跳或刷播放进度代码；这不抵消报名与提交副作用。

[util.py:182–200](https://github.com/gweesin/MoocSpider/blob/5a3c0fb4c51004f63df5b92389d7f5d3464d3a1d/util.py#L182-L200) 的提交 DTO 含 `aid/answers/autoSubmit/evaluateVo/objectiveQList/showAnalysis/subjectiveQList/submitStatus/tid/tname/type`；`submitStatus=1`、type=2、固定测试名称等均为该历史源码行为，不应推导平台通用状态枚举。此处列字段仅为了核实确有提交，不提供可执行提交请求。

### 字段与历史限制

- [convertData2Csv.py:10–17、45–65](https://github.com/gweesin/MoocSpider/blob/5a3c0fb4c51004f63df5b92389d7f5d3464d3a1d/convertData2Csv.py#L10-L65) 消费 `id/title/type/stdAnswer/optionDtos[].content/optionDtos[].answer`。注释映射 type 1单选、2多选、3填空、4判断；这是**题目类型**，不同于 Rhilip 的**单元 contentType**。
- [main.py:74–82](https://github.com/gweesin/MoocSpider/blob/5a3c0fb4c51004f63df5b92389d7f5d3464d3a1d/main.py#L74-L82)、[213–238](https://github.com/gweesin/MoocSpider/blob/5a3c0fb4c51004f63df5b92389d7f5d3464d3a1d/main.py#L213-L238) 把服务端响应去掉部分回调后 `execjs.compile/eval`，相当于执行不可信网络 JS；只读采集重写应使用受限数据解析，不复用此机制。
- 多处请求 `verify=False` 并关闭 TLS 警告（如 main.py:59–60），不能沿用；本文未执行这些调用。
- Cookie 从本地 cookie.txt 读（[util.py:204–223](https://github.com/gweesin/MoocSpider/blob/5a3c0fb4c51004f63df5b92389d7f5d3464d3a1d/util.py#L204-L223)），无登录协议；另一个未被 main 使用的 [cookie.py:13–30](https://github.com/gweesin/MoocSpider/blob/5a3c0fb4c51004f63df5b92389d7f5d3464d3a1d/cookie.py#L13-L30) 甚至会打印 Cookie，本次未创建或读取任何账号 Cookie。
- 2020 年提交、硬编码 DWR 会话／batch、依赖旧页面变量、用正则解析 JS、没有当前鉴权／限流／开放时间校验。源码中对“未提交下次仍拿同份试卷”的解释是作者观察（main.py:160–161），不是本次在线验证或官方契约。

## 面向后续信息获取实现的边界

1. 课程和期次：优先参考 Rhilip 的课程页 termId 与目录 DTO，使用 hello-youni 的 getMocTermDto 交叉对照；旧 HTTP、参数类型和登录要求不能原样假设有效。
2. 作业与考试：这三者只提供内容类型、quiz.contentId、objectTestId、aid 等历史线索；没有足够证据构建作业／考试截止日期、可用状态、完成情况的完整只读模型。保留原字段及来源，不混用 courseId、termId、章 ID、内容 ID、作答 aid。
3. 默认排除 `startTermLearn`、`submitAnswers`、新 aid 申请及任意未知状态变更调用；目录接口也只能称“信息获取候选”，不是已证明服务端无副作用。不能执行整套下载／采题脚本来验证只读需求。
4. 通知：本次阅读的 icourse163 相关请求中未发现通知端点；应明确为证据空缺，继续找独立来源，而不是用课程正文或 quiz DTO 冒充通知。

## 本次检查记录

所有写入限于 `/home/skysight/aigc-project/research/`。已检查 bash 返回状态：pwd、条件浅克隆、git commit／remote 记录、git ls-files、创建笔记目录均成功，没有 `[exit code: N]` 失败标记。阅读使用 read 工具；没有运行任何仓库程序或联网调用 MOOC 业务接口。来源链接均固定到上述 commit，不依赖可变分支。
