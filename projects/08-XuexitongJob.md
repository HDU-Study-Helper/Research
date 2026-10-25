# Marshmellond/XuexitongJob

> 本卡片基于 `repos/XuexitongJob` 单文件源码 `Xuexitong.py`（253 行）逐行核对，接口、参数、行号均直接摘自代码。

| 项 | 内容 |
|---|---|
| 仓库地址 | https://github.com/Marshmellond/XuexitongJob |
| Star | 9（2026-10 抓取） |
| 主语言 | Python |
| License | GPL-3.0 |
| 最近提交 | 2023-11-08（`97c5ab3 Update README.md`） |
| 项目类型 | 只读信息获取 + 邮件提醒（无写操作） |
| 与「信息获取」需求契合度 | ★★★☆☆ |
| 代码规模 | 3 文件；`Xuexitong.py` 253 行（另 LICENSE、README） |

## 一句话定位

一个 253 行的单文件脚本：登录学习通 → 遍历「我学的课」→ 每门课分别请求**作业列表页、考试列表页、mobilelearn 活动接口**，把「未交作业 / 待做考试 / 未完成任务」拼成纯文本邮件，每天定时发给学生本人。

## 覆盖的信息域

| 业务域 | 支持 | 实现方式（接口/页面解析） | 备注 |
|---|---|---|---|
| 课程列表 | ✅ | `POST https://mooc1-1.chaoxing.com/visit/courselistdata` 返回 HTML，用 lxml 解析 `li.course.clearfix` → `div.course-info > a[href]`（`Xuexitong.py:107-114`） | 主动过滤掉含「课程已结束」「本课程未开课」的条目（`:113`） |
| 章节与任务点 | ❌ | — | 完全不读章节 |
| 作业列表/详情 | ✅（仅列表） | `GET https://mooc1.chaoxing.com/mooc2/work/list?...&ut=s&enc=<workEnc>` 解析 `li` 文本判「未交」/「待互评」（`:136-154`） | 只取标题 + 「时间」文案，**不进详情页**，所以没有精确截止时间 |
| 考试安排 | ✅（仅列表） | `GET https://mooc1.chaoxing.com/exam-ans/mooc2/exam/exam-list?...&ut=s&t=<ms>&enc=<examEnc>&openc=<openc>` 解析「待做」（`:159-172`） | 同上，只取标题与时间文案 |
| 通知 | ❌ | — | 无公告/通知接口 |
| 课程资料 | ❌ | — | — |
| 课表 | ❌ | — | — |
| 云盘 | ❌ | — | — |
| 消息/IM | 部分（讨论区只读） | `mobilelearn` 活动接口 + `groupweb` 回复列表接口（`:177-214`） | 不是站内消息，而是「主题讨论」活动的**回复条数**，用于判断有没有参与讨论 |

## 关键接口（从代码提取，注明文件:行）

| 用途 | 方法 | URL / 路径 | 关键参数 | 出处 |
|---|---|---|---|---|
| 预取 JSESSIONID | GET | `https://passport2.chaoxing.com/fanyalogin` | 无 | `Xuexitong.py:58` |
| 登录 | POST | `https://passport2.chaoxing.com/fanyalogin` | `fid=-1`、`uname`、`password`（**明文**）、`refer=https%3A%2F%2Fi.chaoxing.com`、`t=true`、`forbidotherlogin=0`、`validate=""`、`doubleFactorLogin=0`、`independentId=0` | `Xuexitong.py:61-73` |
| 个人空间 | GET | `https://i.chaoxing.com/` | `allow_redirects=False` | `Xuexitong.py:76` |
| 个人信息 | GET | `https://i.chaoxing.com/base?t=<毫秒时间戳>` | `t` | `Xuexitong.py:79` |
| 课程主页 | GET | `https://mooc1-1.chaoxing.com/visit/interaction` | 额外注入 `spaceFid=270`、`spaceRoleId=""` | `Xuexitong.py:84-85` |
| 课程列表 | POST | `https://mooc1-1.chaoxing.com/visit/courselistdata` | `courseType=1`、`courseFolderId=0`、`baseEducation=0`、`superstarClass=""`、`courseFolderSize=0` | `Xuexitong.py:100-108` |
| 课程入口（取 enc） | GET | 课程卡片 `href` → 302 `Location`（mas2_url） | 从 HTML 隐藏域读 `#workEnc`、`#examEnc`、`#openc`、`#clazzid`、`#courseid` | `Xuexitong.py:120-131` |
| 作业列表 | GET | `https://mooc1.chaoxing.com/mooc2/work/list` | `courseId`、`classId`、`...`（取 mas2_url 前 3 个 query 参数）+ `ut=s` + `enc=<workEnc>` | `Xuexitong.py:136-139` |
| 考试列表 | GET | `https://mooc1.chaoxing.com/exam-ans/mooc2/exam/exam-list` | 同上前 3 个参数 + `ut=s` + `t=<ms>` + `enc=<examEnc>` + `openc=<openc>` | `Xuexitong.py:159-163` |
| 活动列表（任务点/测验） | GET | `https://mobilelearn.chaoxing.com/v2/apis/active/student/activelist` | `fid=0`、`courseId`、`classId`、`showNotStartedActive=0`；返回 JSON `data.activeList` | `Xuexitong.py:177-179` |
| 分组任务详情 | GET | `https://mobilelearn.chaoxing.com/v2/apis/taskStu/getActiveInfoForMe` | `fid=0`、`courseId`、`activeId`；判 `data.toAnswerPage==1` | `Xuexitong.py:182-186` |
| 问卷 / 随堂练习详情 | GET | `https://mobilelearn.chaoxing.com/v2/apis/quiz/quizDetail` | `activeId`；判 `data.pptUserAttend is None`（type 14 / 42） | `Xuexitong.py:188-198` |
| 评分活动状态 | GET | `https://mobilelearn.chaoxing.com/v2/apis/score/getStuScoreStatus` | `activeId`；判 `data.userStatus==0`（type 23） | `Xuexitong.py:200-204` |
| 讨论活动详情 | GET | `https://mobilelearn.chaoxing.com/v2/apis/discuss/getTopicDiscussInfo` | `activeId`；取 `data.bbsid`、`data.uuid`（type 5） | `Xuexitong.py:206-209` |
| 讨论回复列表 | GET | `https://groupweb.chaoxing.com/course/topicDiscuss/{bbsid}/{uuid}/getReplyList` | `order=1`、`kw=`、`lastValue=null`；`len(data.datas)<1` 视为未参与 | `Xuexitong.py:210-214` |
| 发邮件 | SMTP | `smtplib.SMTP().connect(mail_host, 25)` | 无 TLS/SSL，25 端口明文 | `Xuexitong.py:22-43`、`:36` |

## 登录与会话

- 登录方式（账号密码 / 短信 / 扫码 / cookie 导入）：**仅账号密码**。手工维护 `JSESSIONID`：先 GET 拿初始 cookie，再 POST 登录，再把 `JSESSIONID` 与新 cookie 合并（`Xuexitong.py:58-74`），随后串行访问 `i.chaoxing.com`、`/base`、`/visit/interaction` 逐跳累积 cookie（`:76-88`）。
- 是否 AES 加密、密钥：**无 AES**，密码明文 POST（`:65`）。
- 会话持久化方式：只存在函数局部变量 `cookies` 字典里，**不落盘**；每次运行重新登录。全局 `headers` 用 `fake_useragent` 随机 UA（`:53`）。
- 关键文件：全部逻辑在 `Xuexitong.py`；配置写死在文件头 `email/mail_host/mail_user/mail_pass`（`:8-11`）与账号数组 `L`（`:13-17`）。

## 架构与工程质量

- 目录结构：单文件脚本，无包、无模块划分；`if __name__ == '__main__'` 里串行处理 `L` 中的多个账号（`:224-252`）。
- 依赖：`requests`、`bs4`、`lxml`、`fake_useragent`、`smtplib`（`README.md:13-19`）；**无 requirements.txt**，版本未锁定。
- 测试：**无测试**。
- 文档质量：README 只有「作用/效果图/环境/开始使用/定时执行」五段，用 HTML 标签写（`README.md:1-35`），未说明字段含义与失败处理。
- 明显缺陷（可验证）：
  - 登录函数是 `while True: try ... except: continue`（`:54-90`），密码错会**无限重试**，没有任何退避或上限。
  - 作业/考试的「时间」是页面文案（`div.time.notOver` 的原文，形如「剩余 3 天」），**没有转成绝对时间戳**，只适合人看。
  - 列表 URL 靠 `mas2_url.split("?")[1].split("&")[:3]` 硬拼（`:136-137`、`:159-162`），假定前 3 个 query 参数就是 courseId/classId/...，超星一旦调整参数顺序即失效。
  - 判状态用整段 HTML 的字符串包含（`"未交" in str(j)`、`"待做" in str(j)`，`:143`、`:167`），没有结构化字段，容易误判（例如标题里含「未交」）。
  - 邮件 25 端口无 TLS，正文为纯文本拼接（`:30`）。
  - 多账号共用一个全局 `headers`（`:46`、`:52`），并发不安全（虽然当前是串行）。

## 可复用性评估

**抓到的字段**
- 作业：`分类`（固定「作业」/「互评作业」）、`标题`（`p.overHidden2.fl` 文本）、`时间`（`div.time.notOver` 原文，或「手动结束」）。
- 考试：`分类`（「考试」）、`标题`、`时间`（同上）。
- 活动类：`分类`（分组任务/问卷/随堂练习/评分/主题讨论）、`标题`（`nameOne`）、`时间`（`nameFour`，空则「手动结束」）。
- 课程：仅课程名（`dd.textHidden.colorDeep`）与课程入口 URL；`courseid`/`clazzid` 从隐藏域取到但**只用于拼 URL，未输出**。
- 不抓：得分、批阅意见、章节进度、通知、课程资料。

**能不能直接当「学习通信息获取接口层」用**
- 部分可用，价值主要在**接口路径清单**：它把「课程列表 → 课程入口 enc → 作业列表 / 考试列表 / 活动列表」这条完整链路走通了，而且**同时给出 mobilelearn v2 JSON 接口和 groupweb 讨论接口**，这是本批 6 个仓库里接口覆盖最全的一份（作业/考试/测验/问卷/分组任务/评分/讨论）。
- 但不能直接当接口层：①输出是拼好的中文文本，不是结构化数据；②没有绝对截止时间；③状态判定靠字符串包含；④没有 courseId/clazzId 与作业的稳定关联输出。

**优点**
- 接口覆盖面最广：`mobilelearn` 的 5 类活动（type 5/14/23/35/42）都做了判定，`groupweb` 讨论回复接口也是独有贡献。
- 登录流程给出了 `fanyalogin` 的完整表单字段（含 `forbidotherlogin`、`doubleFactorLogin`、`independentId`），比 `chaoxing_qq_notification` 的明文 GET 更接近真实前端。
- 用 `data.activeList[].status == 1` + 分类型二次查询的写法，可以精确到「这门课的这条测验我还没做」，粒度比只读作业列表细。

**局限 / 坑**
- 2023 年的代码，`mooc1.chaoxing.com/mooc2/work/list` 与 `exam-ans/mooc2/exam/exam-list` 路径是否仍有效**未验证**（本仓库无测试、无 issue 佐证）。
- 时间字段全是文案，要接提醒系统必须自己补详情页解析。
- GPL-3.0：代码可复用但衍生作品必须同样开源，商业闭源集成不可行。
- 依赖 `fake_useragent` 随机 UA，可能触发风控；无重试/限速。
- 邮件正文用 `--分类:` `--标题:` 这类自造格式（`:145`），解析回去很脆。

## 结论

**接口路径参考价值 > 代码复用价值**。它证明了「作业、考试、任务点」三条读取链路在纯 Cookie 会话下都能走通，并额外贡献了 `mobilelearn` 活动接口与 `groupweb` 讨论接口的完整参数。作为信息获取接口层，缺结构化输出、缺真实截止时间、缺课程标识关联；作为「学习通到底有哪些只读接口」的清单，是本批最值得抄的一份。**不含通知域，不含得分域。**
