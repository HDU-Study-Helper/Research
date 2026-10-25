# lyj0309/chaoxing-xuexitong-autoflush

> 本卡片基于 `repos/chaoxing-xuexitong-autoflush` 全部 25 个文件中的 JS 源码（8 个主模块 + `work/testList.js` + `bank/quesbank.js`，共 1894 行）逐条核对。仓库**无 LICENSE 文件**，仅 `package.json` 里写 `"license": "MIT"`。

| 项 | 内容 |
|---|---|
| 仓库地址 | https://github.com/lyj0309/chaoxing-xuexitong-autoflush |
| Star | 105（2026-10 抓取） |
| 主语言 | JavaScript（Node.js，CommonJS） |
| License | 无 LICENSE 文件（`package.json` 声明 MIT） |
| 最近提交 | 2022-04-15（`git log -1`：`减缓log速度`） |
| 项目类型 | 纯协议发包的自动化刷课程序（**全部为写操作**，几乎没有只读查询封装） |
| 与「信息获取」需求契合度 | ★★☆☆☆（只读接口只有 4 个，但都是关键入口） |
| 代码规模 | 25 个文件 / 1894 行 JS（`work/testList.js` 436 行最长，`player.js` 153、`loginer.js` 197、`chapterTask.js` 176） |

## 一句话定位

2020–2022 年的老牌 Node.js 刷课脚本（README 自述重建自 `RainySY/chaoxing-xuexitong-autoflush`），**用最朴素的 `node-fetch` + cheerio 直接照抄网页端请求**，把「登录 → 课程 → 章节 → 卡片 → 播视频/做测验」串成一条无人值守流水线。它的价值不在工程质量，而在于**接口路径与参数的原始形态最干净**（没有任何抽象层，一眼能看到超星网页端到底调了什么）。

## 覆盖的信息域

| 业务域 | 支持 | 实现方式（接口/页面解析） | 备注 |
|---|---|---|---|
| 课程列表 | ✅ | GET `visit/courselistdata?courseType=1`，cheerio 解析 `#courseList .course` 的 `a[href]` 取 `courseid`/`clazzid` | `courselist.js:14-38`；注释写明「此处需要参数,否则返回的是自己教的课」 |
| 章节与任务点 | ✅ | 章节：GET `mycourse/studentstudycourselist?courseId=&clazzid=`，解析 `.cells` / `.ncells` / `h3`~`h5[id]`（id 去掉 `cur` 前缀）；任务点：GET `knowledge/cards?...&num=N` 抠 `mArg = ` 到 `;\n}catch(e){` 之间的 JSON | `course.js:9-85`（章节）、`course.js:87-135`（任务点），三级章节递归 |
| 作业列表/详情 | 部分 | 只能从任务点 `type == "workid"` 进入 `api/work?api=1&workId=...`；**无作业列表** | `work/testList.js:15-23` |
| 考试安排 | ❌ | 无 | 全仓库无 `exam` 相关路径 |
| 通知 | ❌ | 无 | — |
| 课程资料 | 部分 | 任务点里的 `document` 类型**未处理**（`jobTask.js` 的 `switch` 只处理 `video` 和 `workid`） | `jobTask.js:64-99`；文档/直播任务被直接跳过 |
| 课表 | ❌ | 无 | — |
| 云盘 | ❌ | 无 | — |
| 消息/IM | ❌ | 无 | — |

## 关键接口（从代码提取，注明文件:行）

> 除登录外，所有请求都以 `https://mooc1-1.chaoxing.com/` 为基址（`main.js:17`、`net.js:31` 的 `Referer`、`chapterTask.js:155` 的示例注释）。「用途」列前缀标注 **只读 / 写**。

| 用途 | 方法 | URL / 路径 | 关键参数 | 出处 |
|---|---|---|---|---|
| 【写】快速登录（已废弃通道） | GET | `https://passport2-api.chaoxing.com/v11/loginregister` | `uname=<手机号>`、`code=<密码明文>` | `loginer.js:129-133`，注释 `loginer.js:129`（「快速登陆早就废了」） |
| 【写】验证码登录（回退通道） | POST | `https://passport2-api.chaoxing.com/cxlogin?refer=http%3A%2F%2Fi.mooc.chaoxing.com` | `refer_0x001`、`pid=-1`、`pidName=`、`fid=9136`、`fidName=超星个人网`、`allowJoin=1`、`isCheckNumCode=1`、`f=0`、`uname`、`password`（**明文**）、`numcode` | `loginer.js:165-183` |
| 【只读】验证码图片 | GET | `https://passport2-api.chaoxing.com/num/code` | 返回二进制，存 `verifycode.jpg` 后人工输入 | `loginer.js:108-125` |
| 【只读】课程列表 | GET | `https://mooc1-1.chaoxing.com/visit/courselistdata` | `courseType=1`（必须有，否则返回自己教的课） | `courselist.js:14-38` |
| 【只读】课程章节树 | GET | `https://mooc1-1.chaoxing.com/mycourse/studentstudycourselist?courseId=<courseid>&clazzid=<clazzId>` | 无额外参数；解析 `.cells` 顶级章、`.ncells` 二级、再嵌 `.ncells` 三级；`h3/h4/h5` 的 `id` 去掉 `cur` 前缀才是 knowledgeId | `course.js:9-85`（`Course.getChapters()`） |
| 【只读】任务点卡片 | GET | `https://mooc1-1.chaoxing.com/knowledge/cards?clazzid=<clazzId>&courseid=<courseid>&knowledgeid=<chapid>&num=<i>` | 无 `ut`/`cpi`/`v`，靠 `mArg` 文本切片解析；`num` 从 0 递增直到 JSON.parse 抛错为止（用异常当终止条件） | `course.js:87-135`（`Course.getJobs()`），切片 `course.js:97-99` |
| 【只读】视频资源信息 | GET | `https://mooc1-1.chaoxing.com/ananas/status/<objectId>?k=9790&flag=normal&_dc=<ms>` | 取 `duration`、`dtoken`；`duration` 为空即判定视频失效并跳过 | `player.js:80-95` |
| 【只读】作业入口页 | GET | `https://mooc1-1.chaoxing.com/api/work?api=1&workId=<property.workid>&jobid=<jobid>&needRedirect=true&knowledgeid=<chapterid>&ut=s&clazzId=<classid>&type=&enc=<job.enc>&courseid=<courseid>` | 解析 `#form1` 的 14 个隐藏字段（`courseId/classId/api/workAnswerId/totalQuestionNum/fullScore/knowledgeid/oldSchoolId/oldWorkId/jobid/workRelationId/enc/enc_work/userId`） | `work/testList.js:13-57`（`getWorkEnt()` + `getParams()`） |
| 【写】进入章节（置为已学） | POST | `https://mooc1-1.chaoxing.com/mycourse/studentstudyAjax` | `courseId`、`clazzid`、`chapterId`、`cpi=0`、`verificationcode=` | `chapterTask.js:104-111`（`studyChapter()`） |
| 【写】视频进度上报 | GET | `<reportUrl 去掉域名>/<dtoken>?clazzId=&playingTime=&duration=&clipTime=0_<duration>&objectId=&otherInfo=&jobid=&userid=&isdrag=&view=pc&enc=&rt=0.9&dtype=Video&_t=<ms>` | `reportUrl` 来自卡片 `mArg.defaults.reportUrl`（`course.js:109` 用 `replace("https://mooc1-1.chaoxing.com/","")` 转成相对路径）；`enc = md5("[clazzId][userid][jobid][objectId][current*1000][d_yHJ!$pdA~5][duration*1000][0_duration]")` | `logger.js:8-55`（`sendLog()` L8-32，`encode()` L34-54）；`player.js:67-78`（`doLog()`） |
| 【写】作业提交 | POST | `https://mooc1-1.chaoxing.com/work/addStudentWorkNew?_classId=&courseid=&token=<enc_work>&totalQuestionNum=&ua=pc&formType=post&saveStatus=1&version=1` | form 字段 + `answertype<id>`、`answer<id>`、`answerwqbid`、`pyFlag`（`""` 提交 / `"1"` 暂存） | `work/testList.js:429-440`（`submitTest()` L387-） |

## 登录与会话

- 登录方式（账号密码 / 短信 / 扫码 / cookie 导入）：**仅账号密码**，且是「快速登录 → 失败回退验证码登录」两级降级（`loginer.js:56-62`）。无短信、无扫码。cookie 从 `config.json` 之外**不持久化**（`main.js:35-52` 的 cookie 缓存逻辑被整段注释掉，每次运行都要重新登录）。
- 是否 AES 加密、密钥：**完全没有加密**。`doFastLogin` 直接把 `code=<密码明文>` 拼进 query（`loginer.js:131-136`）；`doLogin` 把 `password` 明文放进 POST body（`loginer.js:172-182`）。这与 FxxkStar（DES）、chaoxing-cli / yatori（AES-CBC）形成鲜明对比——**说明它走的是 `passport2-api` 这个面向 APP 的接口，不是网页 `passport2`**。
- 会话持久化方式：内存 `tough-cookie` CookieJar（`net.js:10`），且**只手工抽取 3 个关键 cookie**：`vc3`、`_uid`、`_d`，拼成 `vc3=...; _uid=...; _d=...;` 字符串（`loginer.js:64-106`）。README 注释明说「cookie 中有三个关键值特别重要」。
- 关键文件：`loginer.js`（登录 + cookie 提取）、`net.js`（fetch 封装 + CookieJar）、`main.js`（组装 `user` 对象，`userid` 取自 cookie `_uid`）。

## 架构与工程质量

- 目录结构：平铺的单文件模块 —— `main.js`（入口）→ `coursepicker.js`（交互选课 + `tty-table` 表格 UI）→ `courseTask.js`（课程循环）→ `chapterTask.js`（章节循环）→ `jobTask.js`（任务点分派）→ `player.js` / `work/testList.js`（具体执行）。`net.js` 是统一 HTTP 层，`logger.js` 是视频上报封装，`bank/quesbank.js` 是外部题库客户端。
- 依赖：`cheerio`（HTML）、`node-fetch@2`、`tough-cookie`、`prompts`、`tty-table`、`clui-live` + `single-line-log`（终端 GUI）、`open`。
- 测试：**无**。`work/testList.js` 是题库逻辑不是测试，`testList` 这个名字容易误判。
- 文档质量：README 极长但**几乎全是安装教程**（Windows/手机/Docker 三套），协议信息只有 config.json 字段说明；无接口文档。README 声明「本程序仅供学习研究程序工程原理」。
- 工程问题（实读发现，值得警告）：
  - `main.js:88` 的 `new task(courses, user, config.speed, config.autotest)` 传入 `config.autotest`，但 `autotest` 变量在 `main.js:85` 算出来后**并未写回 `config`**，导致「自动做测验」开关实际恒为 `undefined`（假值）→ **默认不会自动答题**。
  - `course.js:97-99` 用固定字符串下标切 `mArg`（`indexOf("   mArg = ")` + 10，`indexOf(";\n}catch(e){")`），页面少一个空格就崩。
  - `course.js:126-128` 用 `catch { break }` 把「解析失败」当作「卡片到底」，**真实错误会被静默吞掉**。
  - `chapterTask.js:104` 的 `cpi: 0` 是硬编码，与后续卡片请求里的真实 cpi 不一致。
  - `loginer.js:110` 验证码必须人工看图输入，无法无人值守。
  - 所有请求无重试、无超时、无速率控制（`net.js` 全文无 `timeout`）。
- 反爬对抗：**没有**。无 UA 轮换（固定 Chrome 80）、无 TLS 指纹、无字体解密。

## 可复用性评估

**优点**

- **只读接口的「最原始形态」参考价值高**：`visit/courselistdata`（课程）、`mycourse/studentstudycourselist`（章节三级树）、`knowledge/cards`（任务点）、`ananas/status`（视频信息）、`api/work`（作业入口）这 5 个请求**参数最少、最干净**，适合用来理解接口的最小必要参数集。
- **`mycourse/studentstudycourselist` 是别处没有的章节接口**：FxxkStar 用 `mycourse/studentcourse` + `toOld()` 正则、chaoxing-cli 也用 `studentcourse`、yatori 用 `gas/clazz`，只有它用 `studentstudycourselist` 直接拿三层章节树 HTML，`.cells/.ncells` 结构清晰。
- **视频上报 `enc` 算法注释最完整**：`logger.js:33-46` 逐字段解释了 `md5([clazzId][userid][jobid][objectId][currentMs][d_yHJ!$pdA~5][durationMs][clipTime])` 的每个占位符含义，比 FxxkStar 的 `encode_enc` 更易读。
- **`courselistdata` 的 `courseType=1` 陷阱有注释**（`courselist.js:15-16`），这是很多新手会踩的坑。
- 无构建、无依赖注入，`npm start` 即跑。

**局限 / 坑**

- **必须避开的部分**：`chapterTask.studyChapter()`（`chapterTask.js:104`，进入章节即上报）、`logger.sendLog()`（`logger.js:10`，视频进度上报）、`player.js` 整个 `Player` 类的 `eventLoop`（自动播完）、`work/testList.js` 的 `submitTest()`（`work/testList.js:387`）/ `queryAnswers()`（`:362`）/ `uploadUserAnswers()`（`:349`，把答案写回题库）—— 全是写操作。
- **本仓库本质上不是信息获取工具**：只读代码只占约 15%，且都是为了「刷」服务（拿到 id 就去上报），没有任何结果格式化/导出的设计。
- **登录通道已死**：`/v11/loginregister` 作者自己标注「早就废了」；`cxlogin` 的 `fid=9136`（超星个人网）也是 2020 年的硬编码。**登录部分完全不可复用**。
- **零抽象、零测试、零类型**：`Net.get()` 用 `Object.assign(this.base, {pathname, query})` 直接改实例状态（`net.js:37-41`），并发调用会互相污染。
- **无 LICENSE 文件**：`package.json` 的 MIT 声明法律效力弱于 LICENSE 文件，商用需谨慎。
- **cookie 不持久化**：每次运行都要人工过验证码，无法作为服务长期运行。

## 结论

**只读价值集中在 5 个「最小参数」接口**：`visit/courselistdata`（课程）、`mycourse/studentstudycourselist`（章节三层树）、`knowledge/cards`（任务点）、`ananas/status`（视频/资源信息）、`api/work`（作业入口）。这 5 个可以作为「接口参数对照表」使用，验证其他仓库的调用是否正确。**写操作（`studyChapter`、`sendLog`、`Player`、`submitTest`）以及整个登录模块必须完全避开**——登录通道已失效，写操作属于刷课。

作为「信息获取」的实现参考，它排在本批末位：可读性尚可，但没有抽错处理、没有并发安全、没有格式化输出，且 2022 年后未再维护。
