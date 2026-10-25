# chettoy/FxxkStar

> 本卡片全部结论基于 `repos/FxxkStar` 中实际存在的代码（`fxxkstar.py`，3280 行）；仓库内**不存在** README 所述的「测试版/自动版」代码，凡涉及该部分均标注为未包含。

| 项 | 内容 |
|---|---|
| 仓库地址 | https://github.com/chettoy/FxxkStar |
| Star | 66（2026-10 抓取） |
| 主语言 | Python 3.10+（单文件 3280 行） |
| License | AGPL-3.0 |
| 最近提交 | 2022-11-24（`git log -1`） |
| 项目类型 | 协议逆向库 + 非官方 CLI 客户端（只读为主，附带视频进度上报/签到/作业提交等写操作） |
| 与「信息获取」需求契合度 | ★★★★★ |
| 代码规模 | 8 个文件 / 3280 行（`fxxkstar.py` 3280 行；另有 `glyph_map` 二进制字体映射、`requirements.txt`） |

## 一句话定位

超星/学习通**网页端（mooc1/mooc2-ans/i.chaoxing）+ 移动端（mobilelearn）双协议**的 Python 封装，把「登录 → 课程列表 → 章节 → 任务点卡片 → 视频/文档/直播/作业」整条链路完整走通，是本批仓库中接口覆盖最完整、注释最清晰的单一参考实现。

## 覆盖的信息域

| 业务域 | 支持 | 实现方式（接口/页面解析） | 备注 |
|---|---|---|---|
| 课程列表 | ✅ | HTML 解析 `mooc2-ans/visit/courses/list?v=<ts>`，xpath `//ul[@class='course-list']/li` | 见 `load_course_list()` L625-656 |
| 章节与任务点 | ✅ | `mycourse/studentcourse` iframe 页面 → BeautifulSoup `div.chapter_unit` / `div.chapter_item`，正则 `toOld\('(.*?)',\s*'(.*?)',\s*'(.*?)'\)` 取 courseid/knowledgeId/clazzid；任务点用 `knowledge/cards?...&num=N` 逐卡解析 `mArg` JSON | 章节级未完成数取 `input.knowledgeJobCount`；卡片数取 `studentstudyAjax` 的 `#cardcount` |
| 作业列表/详情 | 部分 | 只能从章节任务点里的 `type == "workid"` 附件进入 `/api/work?api=1&workId=...` 拿单份作业页面 | **没有**「作业列表」聚合接口；无法一次列出全部待做作业 |
| 考试安排 | ❌ | 无 | 全仓库 grep 无 `exam` / `考试` 相关 URL，仅作业提交 |
| 通知 | 部分 | `i.chaoxing.com/base/getNoticeCount`（只返回数量）；课程内活动用 `mobilelearn/v2/apis/active/student/activelist` | 只有未读计数 + 课程活动流，无通知正文列表接口 |
| 课程资料 | 部分 | 文档任务点走 `ananas/status/<objectid>` 取 `pdf` 直链；`insertbook`/`insertimage` 只打印书名/图片标记 | 无「资料」聚合页，仅章节内附件 |
| 课表 | ❌ | 无 | — |
| 云盘 | ❌ | 无 | — |
| 消息/IM | ❌ | 无 | 仅课程活动（签到/直播/会议） |

## 关键接口（从代码提取，注明文件:行）

> 所有行号均指 `fxxkstar.py`。「用途」列前缀标注了 **只读 / 写**。

| 用途 | 方法 | URL / 路径 | 关键参数 | 出处 |
|---|---|---|---|---|
| 【写】账号密码登录 | POST | `https://passport2.chaoxing.com/fanyalogin` | `fid=-1&uname=<手机号明文>&password=<DES-ECB(密码)>&refer=https%3A%2F%2Fi.chaoxing.com&t=true&forbidotherlogin=0&validate=` | `sign_in()` L313-341，URL L314，加密 L316 |
| 【只读】取个人空间首页（拿 302 后的 `?t=` 时间戳） | GET | `https://i.chaoxing.com` → 302 → `https://i.chaoxing.com/base?t=<ms>` | 校验 `<title>` 必须为「个人空间」 | `get_homepage_url()` L508-545 |
| 【只读】未读通知数 | POST | `https://i.chaoxing.com/base/getNoticeCount` | `_t=<js 风格时间串>` | `load_notice_count()` L547-556，URL L548 |
| 【只读】个人信息（姓名/手机/性别/学号） | GET | `https://i.chaoxing.com/base/settings` + `https://passport2.chaoxing.com/mooc/accountManage` | 解析 `div.infoDiv`、`#messageName`、`#messagePhone`、`#messageFid li .xuehao` | `load_profile()` L558-623，URL L574 / L582 |
| 【只读】课程列表 | GET | `https://mooc2-ans.chaoxing.com/visit/courses/list?v=<ms>` | `Referer: https://mooc2-ans.chaoxing.com/visit/interaction` | `load_course_list()` L625-656，URL L626 |
| 【只读】课程详情 + 章节列表 | GET | `https://mooc2-ans.chaoxing.com/mycourse/studentcourse?courseid=&clazzid=&cpi=&ut=s` | 需先 302 到课程页，从 `input[name=courseid/clazzid/cfid/bbsid/cpi]` 取 5 个 id | `load_course_info()` L658-780，URL L680 |
| 【只读】章节页面（拿 `utEnc`、`cpi`） | GET | `https://mooc1.chaoxing.com/mycourse/transfer?moocId=&clazzid=&ut=s&refer=<studentstudy 编码后 URL>` → `studentstudy?chapterId=&courseId=&clazzid=&enc=&mooc2=1` | `enc` 从章节列表页 `var enc = "..."` 正则取 | `load_course_info()` L743-747、`load_chapter()` L872-894 |
| 【只读】章节卡片数量 | POST | `https://mooc1.chaoxing.com/mycourse/studentstudyAjax` | `courseId&clazzid&chapterId&cpi&verificationcode=&mooc2=1`，取响应 `#cardcount` | `read_cardcount()` L825-840，URL L828 |
| 【只读】任务点卡片（视频/文档/直播/作业附件清单） | GET | `https://mooc1.chaoxing.com/knowledge/cards?clazzid=&courseid=&knowledgeid=&num=<i>&ut=s&cpi=&v=20160407-1` | 响应内 `mArg = {...}` 用正则 `mArg = ({[\s\S]*)}catch` 抠出 JSON | `load_chapter()` L903-920，URL L905 |
| 【只读】视频资源信息（时长、dtoken、状态） | GET | `https://mooc1.chaoxing.com/ananas/status/<objectId>?k=1606&flag=normal&_dc=<ms>` | `status` 为 `success/waiting/failed` | `VideoModule._request_status()` L1499-1521，URL L1501 |
| 【只读】文档资源信息（PDF 直链） | GET | `https://mooc1.chaoxing.com/ananas/status/<objectid>?flag=normal&_dc=<ms>` | 返回 `pdf` 字段 | `DocumentModule._request_status()` L1454-1467，URL L1457 |
| 【只读】直播信息 | GET | `https://mooc1.chaoxing.com/ananas/live/liveinfo?liveid=&userid=&clazzid=&knowledgeid=&courseid=&jobid=` | 无 `vdoid` 时回退到 `/api/work?...&type=live` | `LiveModule._request_info()` L1351-1399，URL L1376 |
| 【只读】直播-课程关联 | GET | `https://mooc1.chaoxing.com/ananas/live/relation?courseid=&knowledgeid=&ut=s&jobid=&aid=` | — | 同函数 L1365 |
| 【只读】课程活动/签到列表 | GET | `https://mobilelearn.chaoxing.com/v2/apis/active/student/activelist?fid=&courseId=&classId=&_=<ms>` | `fid` 取自 cookie | `ActiveModule.load_active_list()` L963-985，URL L964 |
| 【只读】班级详情 | GET | `https://mobilelearn.chaoxing.com/v2/apis/class/getClassDetail?fid=&courseId=&classId=` | — | `ActiveModule.load_class_info()` L987-992 |
| 【只读】讨论区/作业入口 URL | GET | `https://mobilelearn.chaoxing.com/v2/apis/class/getTopicAndWorkUrl?DB_STRATEGY=DEFAULT&fid=&courseId=&classId=&cpi=` | 返回 `topicUrl` / `workUrl` | `ActiveModule.load_topic_and_work_url()` L994-1002 |
| 【只读】签到活动详情 | GET | `https://mobilelearn.chaoxing.com/v2/apis/active/getPPTActiveInfo?activeId=` | `otherId` 区分 0 普通/2 二维码/3 手势/4 位置/5 签到码 | `SignInModule.load_active_info()` L1100-1106 |
| 【只读】签到状态 | GET | `https://mobilelearn.chaoxing.com/v2/apis/sign/getAttendInfo?activeId=` | `status`：0 未签/1 成功/2 教师代签/9 迟到/11 过期 | `SignInModule.load_attend_info()` L1108-1114，状态映射 L1116-1134 |
| 【只读】作业页面（题目 HTML） | GET | `https://mooc1.chaoxing.com/api/work?api=1&workId=&jobid=&needRedirect=true&...&enc=&utenc=&courseid=` | 可被 `castscreen=1` 替换为 `/castscreen/chapterwork-look` | `WorkModule._load()` L1593-1655，URL L1610-1611 |
| 【写】签到 | GET | `https://mobilelearn.chaoxing.com/v2/apis/sign/signIn?activeId=` | — | `SignInModule._sign_in()` L1136-1140 |
| 【写】标记活动已读 | GET | `https://mobilelearn.chaoxing.com/ppt/taskAPI/updateIsLook?activeId=&uid=` | — | `ActiveModule.update_is_look()` L1004-1011 |
| 【写】视频进度上报 | GET | `<defaults.reportUrl>/<dtoken>?clazzId=&playingTime=&duration=&clipTime=0_<duration>&objectId=&otherInfo=&jobid=&userid=&isdrag=&view=pc&enc=&rt=0.9&dtype=Video&_t=` | `reportUrl` 来自卡片 `mArg.defaults.reportUrl`；`enc = md5("[clazzId][userid][jobid][objectId][playingTime*1000][d_yHJ!$pdA~5][duration*1000][0_duration]")` | `VideoModule.gen_report_url()` L1529-1547、`encode_enc()` L1549-1555、`video_report_action.run()` L2687-2726 |
| 【写】文档任务完成 | GET | `https://mooc1.chaoxing.com/ananas/job/document?jobid=&knowledgeid=&courseid=&clazzid=&jtoken=` | — | `DocumentModule._misson_doucument()` L1469-1478，URL L1471 |
| 【写】直播任务完成 | GET | `https://zhibo.chaoxing.com/live/saveCourseJob?courseId=&knowledgeId=&classId=&userId=&jobId=&token=` | `token` 从 `live.chaoxing.com/courseLive/newpclive` 页内 iframe `src` 解析 | `LiveModule.misson_live()` L1401-1417，URL L1413 |
| 【写】作业提交前校验 | GET | `https://mooc1.chaoxing.com/work/validate?courseId=&classId=&cpi=` | `status` 1 失败 / 2 需验证码 / 3 正常 | `WorkModule._validate()` L2427-2453，URL L2428 |
| 【写】作业提交 | POST | `https://mooc1.chaoxing.com/work/addStudentWorkNew?_classId=&courseid=&token=<enc_work>&totalQuestionNum=&ua=&formType=&saveStatus=1&version=1` | 表单字段来自 `#form1` + `answerwqbid`（题目 id 逗号拼接） | `module_work_submit()` L2455-2506，URL L2479-2480 |

## 登录与会话

- 登录方式（账号密码 / 短信 / 扫码 / cookie 导入）：**仅账号密码**。`FxxkStarHelper.start_interactive_login()`（L2735）用 `getpass` 交互读手机号/密码，无短信、无扫码实现。
- 是否 AES 加密、密钥：**不是 AES，是 DES**。`encrypt_by_DES()`（L302-311）：`DES.MODE_ECB` + `PKCS7(64)` padding + `.hex()`，密钥 `"u2oh6Vu^"`（L316 硬编码）。
  - ⚠️ 与 chaoxing-cli / yatori 的 AES-CBC(`u2oh6Vu^HWe4_AES`) 不同，说明超星不同登录入口的加密方式不一致；本仓库走的是网页版 `fanyalogin` 老通道。
- 会话持久化方式：`star.json.zst`（zstd 压缩的 JSON），含 cookie、`uid`、课程列表、课程详情、章节、媒体信息；`save_state()` L276-288、`read_state_from_file()` L3200、`save_state_to_file()` L3209。cookie 全部保存在内存 `MyAgent.cookies`，每次响应 `set-cookie` 自动 merge（`request()` L392-395）。
- 关键文件：`fxxkstar.py`（全部逻辑）、`glyph_map`（zstd 压缩的字形表，用于超星 `cxSecretStyle` 字体反爬解密，`CxUncovering` L1191-1246）。

## 架构与工程质量

- 目录结构：**单文件 3280 行**，无包结构。按类划分：`MyAgent`（会话/headers）→ `FxxkStar`（协议层）→ `ActiveModule` / `SignInModule`（活动与签到）→ `AttachmentModule` 及 `Live/Document/Video/WorkModule`（任务点）→ `FxxkStarHelper`（CLI 交互）。
- 依赖：`requests`、`beautifulsoup4`、`lxml`、`pycryptodome`（DES）、`cryptography`（padding）、`fontTools`（字体反爬）、`zstandard`（状态与字形表）、`Brotli`。
- 测试：**无任何测试**（无 tests 目录、无 pytest 配置）。
- 文档质量：README 中英双语，接口清单准确；代码内 docstring/注释密度较高（如 `load_chapter()` 的 `chapter_meta` 示例、`gen_report_url` 的参数拼接）。但**无类型标注覆盖**（大量 `dict`、`Any` 隐式）。
- 「测试版(自动) vs 学习版(只读)」的真相：README 声称测试版含「自动签到/自动看视频/自动完成课后题」，但**本仓库代码中这些能力全部存在**（`auto_submit_work` L55、`video_report_action` L2669、`module_work_submit` L2455、`correct_answers` L2508）。也就是说公开仓库已是完整功能版，所谓「学习版」只是分发策略，并非代码裁剪。这一点对评估很关键：**不能把它当作纯只读库**。
- 反爬对抗：`url_302()` L368-369 检测 `antispiderShowVerify.ac` 并抛错；`CxUncovering`（L1191）用 zstd 字形表 + `fontTools` 还原被替换字形的题目文本；`experimental_fix_ttf()` L3063 是 OCR 备选方案。

## 可复用性评估

**优点**

- **只读链路可直接照抄**：`load_course_list` → `load_course_info` → `load_chapter` → `VideoModule/DocumentModule._request_status` 是一条完整、可验证的信息获取路径，参数含义在代码里写得很清楚（`chapter_meta` 有完整示例，L851-859）。
- **接口覆盖面最广**：课程、章节、任务点卡片、视频/文档/直播直链、作业题目、活动列表、签到状态、班级详情，一张卡片能对上本批仓库的大半需求。
- **双协议并存**：既用网页端 `mooc1/mooc2-ans`（HTML 解析），也用移动端 `mobilelearn/v2/apis/*`（JSON），后者对信息获取更友好，可直接拿 JSON。
- **字体反爬方案完整**：`glyph_map` + `CxUncovering` 可解 `cxSecretStyle`，对抓作业/考试题目文本很关键。
- **无外部服务依赖**：纯 `requests`，无数据库、无 Docker、无中间件，迁移成本低。

**局限 / 坑**

- **必须避开的部分**：`SignInModule._sign_in`（L1136）、`update_is_look`（L1004）、`video_report_action.run`（L2687）、`_misson_doucument`（L1469）、`LiveModule.misson_live`（L1401）、`module_work_submit`（L2455）—— 全部是**写操作**（签到、上报进度、提交作业），属于刷课行为，不应复用。
- **无作业/考试列表聚合**：只能从章节卡片逐个抠 `workid`，做「全部待做作业」需要自己遍历所有课程 × 所有章节 × 所有卡片，请求量 = O(课程×章节×卡片)，很容易触发风控。
- **完全无考试能力**：grep 无 `exam` 相关 URL，考试安排需另找实现（见 yatori 卡片）。
- **DES 密钥与登录通道可能已失效**：2022 年的 `fanyalogin` + DES-ECB(`u2oh6Vu^`) 与 2026 年 chaoxing-cli 记录的 AES-CBC 不同，超星大概率已升级；直接复用登录会失败，但**只读接口的 URL/参数结构仍然有效**。
- **强依赖 HTML 结构**：`load_course_info` 用 `div.chapter_unit` / `toOld(...)` 正则，页面改版即崩；无降级方案。
- **单文件 + 无测试 + 无类型**：改造为库需要先拆分。
- **AGPL-3.0**：若作为服务端组件分发，需开源整个衍生作品，商业集成需评估。

## 结论

**这是本批中「只读信息获取」参考价值最高的一个**：课程列表、章节、任务点、视频/文档直链、作业题目、活动/签到状态全部有可运行代码，且带字体反爬方案。复用策略应是「**只取 `FxxkStar` 类 + `AttachmentModule` 家族的只读方法**」，明确剔除 `SignInModule`、`video_report_action`、`module_work_submit`、`mission_*` 等写操作。考试与作业列表聚合需从 yatori-go-core 补齐。
