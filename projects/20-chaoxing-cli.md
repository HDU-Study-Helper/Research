# menghuanshiguang/chaoxing-cli

> 本卡片基于 `repos/chaoxing-cli` 的 `chaoxing.py`（1753 行）与 `README.md`（94 行）逐条核对；README 中的登录逆向说明已在代码里找到对应实现，个别不一致处已标注。

| 项 | 内容 |
|---|---|
| 仓库地址 | https://github.com/menghuanshiguang/chaoxing-cli |
| Star | 1（2026-10 抓取） |
| 主语言 | Python 3（`chaoxing.py` 1753 行 + `cxlib/` 320 行） |
| License | MIT（`LICENSE`：`Copyright (c) 2026 menghuanshiguang`） |
| 最近提交 | 2026-08-05（`git log -1`：`docs: MIT License`） |
| 项目类型 | 协议逆向 CLI（只读查询 + 刷课/提交等写操作并存） |
| 与「信息获取」需求契合度 | ★★★★☆ |
| 代码规模 | 16 个文件 / 约 2167 行（`chaoxing.py` 1753、`cxlib/font_decoder.py` 87、`cxlib/cxsecret_font.py` 233；`resource/parts/font_map.part00-08` 为分片的字体映射表） |

## 一句话定位

2026 年的新一代超星 CLI，**登录逆向文档是本批最完整的**（账密 AES-CBC / 短信验证码 / APP 扫码三套流程全部落地并注明参数），并在此基础上提供课程、章节、任务点、进度、思考讨论、作业的查询与刷课命令。

## 覆盖的信息域

| 业务域 | 支持 | 实现方式（接口/页面解析） | 备注 |
|---|---|---|---|
| 课程列表 | ✅ | POST `mooc2-ans/visit/courselistdata`，BeautifulSoup 解析 `div.course`；支持二级文件夹（`visit/interaction` 的 `ul.file-list>li`） | 输出 courseId / clazzId / cpi / 教师 / 状态（进行中/课程已结束/未开放） |
| 章节与任务点 | ✅ | 章节：GET `mycourse/studentcourse` 解析 `.chapter_td > .chapter_unit`；任务点：GET `mooc-ans/knowledge/cards` 抠 `mArg={...}` JSON 的 `attachments` | 任务点字段含 `jobid/mid/objectId/enc/jtoken/otherinfo/isPassed/playTime/attDuration/videoFaceCaptureEnc` |
| 作业列表/详情 | 部分 | 只能从任务点 `type == "workid"` 进入 `mooc-ans/api/work?api=1&workId=...`；**无课程级作业列表接口** | 但作业页状态识别做得很细：已批阅/教师未创建/未开放/已结束都能识别并跳过 |
| 考试安排 | ❌ | 无 | 仅在作业页文本匹配「考试已经结束」；无考试列表/详情接口 |
| 通知 | ❌ | 无 | grep 无 `getNoticeCount` / `activelist` |
| 课程资料 | 部分 | 文档任务点 `ananas/job/document`、阅读任务点 `ananas/job/readv2`；无资料聚合页 | — |
| 课表 | ❌ | 无 | — |
| 云盘 | ❌ | 无 | — |
| 消息/IM | ❌ | 无 | — |

## 关键接口（从代码提取，注明文件:行）

> 行号均指 `chaoxing.py`。「用途」列前缀标注 **只读 / 写**。

| 用途 | 方法 | URL / 路径 | 关键参数 | 出处 |
|---|---|---|---|---|
| 【写】账号密码登录 | POST | `https://passport2.chaoxing.com/fanyalogin` | `fid=-1`、`uname=AES(手机号)`、`password=AES(密码)`、`refer=https%3A%2F%2Fi.chaoxing.com`、`t=true`、`forbidotherlogin=0`、`validate=`、`doubleFactorLogin=0`、`independentId=0`、`independentNameId=0` | `login_password()` L136-178，URL L138 |
| 【写】短信验证码登录 | POST | `https://passport2.chaoxing.com/fanyaloginbycode` | `fid=-1`、`uname=<手机号明文>`、`verCode=urlencode(AES(验证码))`、`refer`、`doubleFactorLogin`、`independentNameId` | `login_smscode()` L180-209，URL L183 |
| 【写】扫码-取 uuid/enc | GET | `https://passport2.chaoxing.com/mlogin?fid=-1&newversion=true&refer=<编码后>` | 从 HTML 正则取 `<input id="uuid" value=...>`、`<input id="enc" value=...>` | `login_qrcode()` L220-289，页面 L224，解析 `load_text_field()` L211-218 |
| 【只读】扫码-取二维码图 | GET | `https://passport2.chaoxing.com/createqr?uuid=<uuid>&fid=-1` | 返回 PNG；可选 pyzbar 解码成终端 ASCII 二维码 | `login_qrcode()` L235 |
| 【只读】扫码-轮询状态 | POST | `https://passport2.chaoxing.com/getauthstatus` | body `enc=<enc>&uuid=<uuid>`；`status=true` 成功、`type=4` 已扫待确认、`type=6` 已取消；间隔 3s、上限 55 次 | `login_qrcode()` L252-289，常量 `QR_POLL_INTERVAL`/`QR_POLL_LIMIT` L39-40 |
| 【只读】登录态校验 | GET | `https://i.chaoxing.com/space/index?t=<ts>` | 302 且 `Location` 含 `login` 即失效 | `validate_session()` L118-134，URL L124 |
| 【只读】当前用户信息 | GET | `https://i.chaoxing.com/base` | 正则 `"nickname"\s*:\s*"([^"]+)"`；uid/fid 取自 cookie | `cmd_whoami()` L748-768，URL L757 |
| 【只读】课程列表（含二级文件夹） | POST | `https://mooc2-ans.chaoxing.com/mooc2-ans/visit/courselistdata` | `courseType=1&courseFolderId=0&query=&superstarClass=0`；文件夹 id 来自 GET `visit/interaction` | `get_course_list()` L449-477，URL L458；解析 `_decode_course_list()` L386-432 |
| 【只读】章节 + 每章任务点统计 | GET | `https://mooc2-ans.chaoxing.com/mooc2-ans/mycourse/studentcourse?courseid=&clazzid=&cpi=&ut=s` | 解析 `.chapter_td > .chapter_unit`、`div.chapter_item[id^=cur]`、`span.bntHoverTips`（含「已完成」）、`input.knowledgeJobCount` | `get_chapter_points()` L559-593，URL L562-565 |
| 【只读】任务点卡片（视频/音频/文档/答题/阅读/直播） | GET | `https://mooc1.chaoxing.com/mooc-ans/knowledge/cards?clazzid=&courseid=&knowledgeid=&ut=s&cpi=&v=2025-0424-1038-3&mooc2=1&num=0` | 正则 `mArg=\{(.*?)\};` 后 `json.loads("{"+...+ "}")`；「章节未开放」单独返回 | `get_knowledge_jobs()` L645-698，URL L655 |
| 【只读】思考讨论话题列表 | GET | `https://mooc1.chaoxing.com/mooc-ans/knowledge/cards?...&num=2` | 过滤 `property.module == "insertbbs"`，取 `mid`(mtopicid)/`jobid`/`title`/`aid` | `get_discuss_topics()` L770-804，URL L781 |
| 【只读】讨论话题完成状态 + groupweb 链接 | GET | `https://mooc1.chaoxing.com/mooc-ans/bbscircle/chapter?mtopicid=&jobid=&isPortal=false&knowledgeid=&ut=s&clazzId=&enc=&utenc=undefined&courseid=&isJob=false` | 正则 `id="isFinished" value="..."`、`data="(https://groupweb[^"]*replysList[^"]*)"`，再从中拆 `bbsid`/`topic_uuid` | `get_topic_status()` L806-834，URL L819 |
| 【只读】讨论回复列表 | GET | `https://groupweb.chaoxing.com/pc/invitation/getReplyList?bbsid=&uuid=&order=&lastValue=` | 分页用上一页最后一条的 `id` 作 `lastValue` | `get_reply_list()` L883-905，URL L891 |
| 【只读】视频资源信息（dtoken/duration） | GET | `https://mooc1.chaoxing.com/ananas/status/<objectId>?k=<fid>&flag=normal` | `Referer` 用 `ananas/modules/video/index.html?v=2025-0725-1842` | `get_video_info()` L1071-1083，URL L1076 |
| 【只读】作业题目（含字体解密） | GET | `https://mooc1.chaoxing.com/mooc-ans/api/work?api=1&workId=&jobid=&originJobId=&needRedirect=true&skipHeader=true&knowledgeid=&ktoken=&cpi=&ut=s&clazzId=&enc=&mooc2=1&courseid=` | 解析 `.singleQuesId` 或 `.TiMu`、`.Zy_TItle`、`ul li`；`cxSecretStyle` 时用 `cxlib.font_decoder.FontDecoder` 解码 | `fetch_work_questions()` L1297-1433，URL L1313 |
| 【写】视频进度上报 | GET | `https://mooc1.chaoxing.com/mooc-ans/multimedia/log/a/<cpi>/<dtoken>` | `clazzId&playingTime&duration&clipTime=0_<d>&objectId&otherInfo&courseId&jobid&userid&isdrag=3&view=pc&enc&rt&dtype&_t`；`enc = md5("[clazzId][userid][jobid][objectId][playingTime*1000][d_yHJ!$pdA~5][duration*1000][0_duration]")` | `video_progress_log()` L1097-1149，URL L1130；`get_enc()` L1064-1069 |
| 【写】文档任务完成 | GET | `https://mooc1.chaoxing.com/ananas/job/document?jobid=&knowledgeid=&courseid=&clazzid=&jtoken=&_dc=` | — | `study_document()` L1202-1224，URL L1208 |
| 【写】阅读任务完成 | GET | `https://mooc1.chaoxing.com/ananas/job/readv2?jobid=&knowledgeid=&jtoken=&courseid=&clazzid=` | — | `study_read()` L1226-1248，URL L1232 |
| 【写】空任务点 | GET | `https://mooc1.chaoxing.com/mooc-ans/mycourse/studentstudyAjax` | `courseId&clazzid&chapterId&cpi&verificationcode=&mooc2=1&microTopicId=0&editorPreview=0` | `study_emptypage()` L1250-1263，URL L1258 |
| 【写】作业提交 | POST | `https://mooc1.chaoxing.com/mooc-ans/work/addStudentWorkNew` | 表单隐藏字段 + `answer<qid>`/`answertype<qid>`/`answerwqbid` | `study_work()` L1265-1295，URL L1282；`cmd_work_answer()` L1490-1574，URL L1557 |
| 【写】讨论发回复 | POST | `https://groupweb.chaoxing.com/pc/invitation/<topic_uuid>/addReplys` | `courseId&classId&replyId=-1&uuid=<uuid4>&topic_content&anonymous&urlToken&bbsid` | `add_discuss_reply()` L847-868，URL L852 |
| 【写】删除自己的回复 | POST | `https://groupweb.chaoxing.com/pc/invitation/<topic_uuid>/deleteReply?uuid=<reply_uuid>` | — | `delete_discuss_reply()` L870-881，URL L873-874 |

## 登录与会话

- 登录方式（账号密码 / 短信 / 扫码 / cookie 导入）：**四者齐全**——账密 `login_password()`、短信 `login_smscode()`、APP 扫码 `login_qrcode()`、以及 cookie 导入（`~/.chaoxing/cookies.txt`，`new_session(with_cookies=True)` L107-115 自动加载）。
- 是否 AES 加密、密钥：**AES-128-CBC，key = iv = `u2oh6Vu^HWe4_AES`，PKCS7 padding，输出 Base64**。实现见 `AESCipher`（L61-86），常量 `AES_KEY` L24。逐字注释：「对齐 passport 前端 CryptoJS.AES.encrypt」（L58-60）。
- 三套登录流程的完整参数（README L40-88 与代码一致，仅一处差异见下）：
  1. **账号密码** `POST /fanyalogin`：`uname=AES(手机号)`、`password=AES(密码)`、`fid=-1`、`refer=https%3A%2F%2Fi.chaoxing.com`、`t=true`、`forbidotherlogin=0`、`validate=`、`doubleFactorLogin=0`、`independentId=0`、`independentNameId=0`。成功后**必须跟随响应里的 `url` 字段跳转**以补全 cookie（L160-168）。
  2. **短信验证码** `POST /fanyaloginbycode`：`uname=<手机号明文>`、`verCode=urlencode(AES(验证码))`、`fid=-1`、`refer` 同上、`doubleFactorLogin`、`independentNameId`。
  3. **APP 扫码**：`GET /mlogin?fid=-1&newversion=true&refer=...` 拿 `uuid`/`enc` → `GET /createqr?uuid=&fid=-1` 取二维码 PNG → `POST /getauthstatus`（body `enc`、`uuid`）轮询，`status=true` 成功、`type=4` 已扫待确认、`type=6` 已取消；3s 一次、最多 55 次（≈2.7min）。二维码真实内容为 `https://passport2.chaoxing.com/toauthlogin?uuid=..&enc=..&type=0`（README L86）。
- 错误分支（代码比 README 更细，值得注意）：`weakpwd` → 提示去 `/v11/updateweakpwd` 改弱密码；`containTwoFactorLogin` → 提示改用扫码/验证码（L170-177）。
- ⚠️ **README 与代码的一处差异**：README L48 写 `uname = AES(手机号)`，代码 `login_password()` L142 确实是 `cipher.encrypt(phone)`，二者一致；但同批 FxxkStar 用的是 **DES-ECB + 密钥 `u2oh6Vu^`** 走同一个 `/fanyalogin`。说明两个仓库抓的是不同时期的协议，**本仓库（2026）的 AES-CBC 版本更新、更可信**。
- 会话持久化方式：纯文本 `~/.chaoxing/cookies.txt`，`k=v` 用 `;` 拼接（`save_cookies()` L88-93、`load_cookies_dict()` L95-105）；无加密、无过期时间字段。
- 关键文件：`chaoxing.py`（全部命令 + 协议）、`cxlib/font_decoder.py` + `cxlib/cxsecret_font.py`（`cxSecretStyle` 字体反爬解码，`resource/parts/font_map.part00-08` 为映射表分片）。

## 架构与工程质量

- 目录结构：单文件 CLI + 一个 `cxlib` 字体解密子包 + `resource/` 资源。命令层（`cmd_*`）与协议层（`get_*` / `study_*` / `login_*`）分离得比较干净，`argparse` 子命令在 `build_parser()` L1633-1742。
- 依赖：`requests`、`pyaes`、`qrcode`、`Pillow`；终端 ASCII 二维码需 `pyzbar`+`zbar`（可选，缺失时降级为提示图片路径，L280-289）。`beautifulsoup4`/`lxml`/`fonttools` 在 README 里列为依赖但未写进 `requirements.txt`（`requirements.txt` 只有 requests/pyaes/qrcode/Pillow）。
- 测试：**无**。
- 文档质量：**本批最好**。README 把登录协议逐字段列出（含 `toauthlogin` 二维码内容、轮询上限、状态码语义），并明确标注「已结课课程学习上报/讨论完成状态会被平台冻结(403)，只能看不能刷」——这条对只读复用的价值很高。
- 工程细节亮点：403 风控自动刷新 `dtoken` 重试一次（`video_progress_log()` L1139-1147）；作业页四种异常态（已批阅/教师未创建/未开放/已结束）分别识别并给出中文原因（L1320-1332），避免把空壳页面当题目解析。

## 可复用性评估

**优点**

- **登录部分可直接复用且是最新的**：三套流程 + AES 参数 + 弱密码/二次验证错误分支都写全了，比 FxxkStar 的 DES 老通道可靠。
- **纯只读接口清单清晰**：`get_course_list`（L449）、`get_chapter_points`（L559）、`get_knowledge_jobs`（L645）、`get_discuss_topics`（L770）、`get_topic_status`（L806）、`get_reply_list`（L883）、`get_video_info`（L1071）、`fetch_work_questions`（L1297）—— 这 8 个函数**全部只发 GET/POST 查询、不改变服务端状态**，可直接用于信息获取。
- **任务点字段最全**：`get_knowledge_jobs` 把 `objectId`/`enc`/`jtoken`/`otherinfo`/`attDurationEnc`/`videoFaceCaptureEnc` 全解析出来（L678-695），做「任务点清单」几乎不用再补。
- **状态语义明确**：课程状态区分「进行中 / 课程已结束 / 未开放」（L392-397），可据此过滤掉已结课课程，避免无谓请求。
- **字体反爬可用**：`cxSecretStyle` + `FontDecoder` 已封装，作业题目文本能还原。

**局限 / 坑**

- **必须避开的部分**：`video_progress_log`（L1097）、`study_document`（L1202）、`study_read`（L1226）、`study_emptypage`（L1250）、`study_work`（L1265）、`cmd_work_answer`（L1490）、`add_discuss_reply`（L847）、`delete_discuss_reply`（L870）—— 都是写操作。注意 `study_document`/`study_read` 虽然只是「GET 一次」，但语义是**上报任务点完成**，属于写操作，不能当只读用。
- **无考试、无通知、无课表、无云盘**：四块空白，需从 yatori-go-core 补。
- **无作业列表**：同样只能靠遍历章节任务点。
- **课程列表走的是 `visit/courselistdata`（网页端）**，与 yatori 用的 `mooc1-api/mycourse/backclazzdata`（移动端）不同；前者依赖 HTML 结构，后者返回 JSON，稳定性上前者更脆。
- **`requirements.txt` 与 README 不一致**：按 `requirements.txt` 装会在 import `bs4` 时失败。
- **1 star、单作者、无测试**：作为「文档参考」极佳，作为「生产依赖」风险高。

## 结论

**登录逆向文档 + 只读查询函数是本仓库最大价值**。建议把 `login_*`（三套流程）、`get_course_list`、`get_chapter_points`、`get_knowledge_jobs`、`get_discuss_*`、`fetch_work_questions` 作为信息获取层的主要参考，写操作（`study_*`、`video_progress_log`、`add_discuss_reply`、`delete_discuss_reply`、`cmd_work_answer`）整段排除。考试与通知需另寻实现。
