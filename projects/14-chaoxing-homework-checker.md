# Zhanghuaimin-233/chaoxing-homework-checker

> 本卡片基于 `repos/chaoxing-homework-checker` 的单文件 userscript（1,257 行）与仓库自带 `API.md`（239 行，作者用 CDP 逆向所得）核对；`API.md` 的每条接口都能在 `chaoxing-homework-checker.user.js` 里找到对应调用行。**该项目只取作业标题/状态/截止时间，完全不取题目内容。**

| 项 | 内容 |
|---|---|
| 仓库地址 | https://github.com/Zhanghuaimin-233/chaoxing-homework-checker |
| Star | 4（2026-10 抓取） |
| 主语言 | JavaScript（Tampermonkey userscript，v2.2.1） |
| License | GPL-3.0 |
| 最近提交 | 2026-06-12（`be7ab7d 修改readme信息`） |
| 项目类型 | 只读信息获取（HTTP 接口 + HTML 解析），全部 `GET`，无写操作 |
| 与「信息获取」需求契合度 | ★☆☆☆☆（题目维度为 0；作业清单/状态维度 ★★★★☆） |
| 代码规模 | 10 文件；`chaoxing-homework-checker.user.js` 1,257 行 + `tests/auto-refresh-decision.test.mjs`，合计 1,361 行 |

## 一句话定位

一个「作业状态看板」油猴脚本：用 `GM_xmlhttpRequest` 带浏览器 Cookie 打学习通 Web 接口，拉全部课程的作业清单，在悬浮面板里按课程分组、按状态（未交/待互评/待批阅/已完成/已过期）筛选，**不进入作业详情、不解析题目**。

## 覆盖的信息域

| 业务域 | 支持 | 实现方式（接口/页面解析） | 备注 |
|---|---|---|---|
| 课程列表 | ✅ | `GET https://mooc1-api.chaoxing.com/mycourse/backclazzdata?view=json&rss=1`，JSON 解析 `channelList[].content.course.data[]`（`chaoxing-homework-checker.user.js:219-248`） | 取 `courseId`/`classId`/`cpi`/课程名/教师/`isretire`/`endDate`；`isValidId` 纯数字校验后才收 |
| 章节与任务点 | ❌ | — | 未实现 |
| 作业列表/详情 | 部分（**仅列表**） | 先取 `workEnc`，再 `GET https://mooc1.chaoxing.com/mooc-ans/mooc2/work/list` 解析 HTML（`:249-300`） | 有标题/状态/剩余时间/互评标签/详情页 URL；**无题目、无答案、无得分** |
| 考试安排 | ❌ | — | 未实现 |
| 通知 | ❌ | — | 未实现 |
| 课程资料 | ❌ | — | — |
| 课表 | ❌ | — | — |
| 云盘 | ❌ | — | — |
| 消息/IM | ❌ | — | — |

## 关键接口（从代码提取，注明文件:行）

> 接口清单同时见 `API.md`（作者整理），下表把 `API.md` 的章节与脚本实际调用行对上。

| 用途 | 方法 | URL / 路径 | 关键参数 | 出处 |
|---|---|---|---|---|
| 课程列表 | GET | `https://mooc1-api.chaoxing.com/mycourse/backclazzdata` | `view=json`、`rss=1`；返回 `channelList[].content.{id,cpi,isretire,endDate,course.data[]}` | `user.js:220`；`API.md:9-50` |
| 课程中间页（取 workEnc） | GET | `https://mooc1.chaoxing.com/visit/stucoursemiddle` | `courseid`、`clazzid`、`cpi`、`ismooc2=1`、`v=2` | `user.js:207-209`（拼 URL）、`:249-262`（请求+解析）；`API.md:56-73` |
| workEnc 提取 | DOM / 正则 | 上一步返回的 HTML | `<input id="workEnc" value="…">`；兜底 `enc=([a-f0-9]{32})` | `user.js:252-260`；`API.md:69-73` |
| 作业列表 | GET | `https://mooc1.chaoxing.com/mooc-ans/mooc2/work/list` | `courseId`、`classId`、`cpi`、`enc`(workEnc)、`pageNum`（从 1 开始） | `user.js:264-267`；`API.md:79-89` |
| 作业条目解析 | DOM | 返回 HTML | `li[data]`（详情页 URL）、`.overHidden2`（标题）、`.status`（状态）、`.time`（剩余时间，含 `notOver` class）、`.label`（互评）、`.tag` class（`icon-zy`/`icon-zy-g`/`icon-hp-gy`） | `user.js:271-286`；`API.md:92-137` |
| 分页 | DOM | `#page` 下 `<li>` | 排除 `xl-prevPage`/`xl-nextPage`，取最大数字为 `totalPages` | `user.js:288-300`；`API.md:188-200` |
| 互评截止时间 | GET | 作业条目的 `data` URL（互评详情页 `mooc2/work/eval-list`） | 从 `.hpInfo` 文本 `互评时间：MM-DD HH:mm 至 MM-DD HH:mm` 取「至」后时间 | `user.js:301-313`；`API.md:174-186` |
| 作业详情页（仅文档记录） | GET | `https://mooc1.chaoxing.com/mooc-ans/mooc2/work/task` | `courseId`、`classId`、`cpi`、`workId`、`answerId`、`enc` | `API.md:206-216`（**脚本未请求此接口**，只把 `li[data]` 的 URL 用于跳转） |
| 状态文案判定 | 正则 | — | `未交/未提交`→待办；`待互評/待互评`→互评；`待批閱/待批阅/待批改`→待批；`已完成/已批改/已互評/已互评`→完成 | `user.js:212-215`；`API.md:138-146` |
| 过期判定 | 逻辑 | — | 未交且无 `.time` → 已过期（平台把 `.time` 整个移除）；有 `.time` 但无 `notOver` → 已过期 | `user.js:315-330`；`API.md:148-172` |

## 登录与会话

- 登录方式（账号密码 / 短信 / 扫码 / cookie 导入）：**Cookie 复用**。脚本不做登录，依赖浏览器已登录的 `chaoxing.com` 会话；`GM_xmlhttpRequest` 自动携带 Cookie，`@connect` 只放行 `mooc1-api.chaoxing.com`、`mooc1.chaoxing.com`、`mooc2-ans.chaoxing.com`（`user.js:14-16`）。
- 是否 AES 加密、密钥：**无**。不涉及登录加密，也无任何加密实现。
- 会话持久化方式：平台会话由浏览器 Cookie 维持；脚本自身只把「课程列表缓存 / 各课程作业缓存 / 已选课程 / 已忽略作业 / 筛选状态 / 自动刷新配置」写 `GM_setValue`（`user.js:388-425`、`:459-468`、`:732-763`），缓存 TTL 30 分钟（`user.js:26`）。
- 关键文件：`chaoxing-homework-checker.user.js`（全部逻辑）、`API.md`（接口文档）、`greasyfork-description.md`（发布页文案）。

## 架构与工程质量

- 目录结构：单文件脚本，内部分区为 样式 → 工具（`gmFetch`/`gmFetchWithRetry`/`parseHTML`/`safeUrl`）→ 核心抓取（`fetchCourseList`/`fetchWorkEnc`/`fetchHomeworkList`/`fetchPeerReviewDeadline`/`fetchCourseHomework`/`fetchAllHomework`）→ 两层缓存 → 课程选择/忽略管理/自动刷新 → UI 渲染（`createUI`）。仅在顶层窗口注入（`user.js:23`）。
- 依赖：**零外部依赖**，只用油猴 API `GM_xmlhttpRequest`、`GM_addStyle`、`GM_setValue`、`GM_getValue`（`user.js:10-13`）+ 原生 `DOMParser`。
- 测试：只有 1 个测试文件 `tests/auto-refresh-decision.test.mjs`（纯函数 `shouldAutoRefreshOnLoad` 的判定），抓取与解析层**无测试**。
- 文档质量：`README.md` 详尽（功能、安装、风控声明），`API.md` 是本批**少见的、结构完整的接口文档**：每个端点带参数表、真实响应片段、字段选择器表、状态文案对照、分页结构，甚至记录了「已过期作业 `.time` 元素被完全移除」这类坑（`API.md:159-172`）。
- 反爬/风控意识：显式声明可能触发风控（`README.md` 风控章节），做了并发 3、同课程分页间隔 500ms、15s 超时、最多 2 次重试（`user.js:26`、`:332-357`、`:150-160`），并建议追踪课程不超过 12 门。

## 可复用性评估

**抓到的字段**
- 课程：`courseId`、`classId`、`cpi`、`name`、`teacher`（`teacherfactor`）、`isretire`（0 正常 / -1 已结课 / 1 已归档）、`endDate`（`user.js:226-235`）。
- 作业：`title`、`status`（原始文案）、`deadline`（「剩余 90 小时 37 分钟」原文）、`timeNotOver`、`isPeerReview`、`url`（详情页 URL）、`peerReviewEnd`（互评截止 `MM-DD HH:mm`）（`user.js:274-286`、`:301-313`）。
- **不抓**：题目、选项、答案、解析、得分、考试、通知、章节、资料。

**是否有字体加密 / 反爬**
- **无字体加密问题**——它根本不读题目文本，只读作业标题与状态文案，`font-cxsecret` 那套对它无影响。
- 反爬主要是**行为层风控**：并发限制、请求间隔、重试、缓存 TTL，以及 `API.md:233-239` 明确写的「短时间大量请求可能触发验证码」。
- `workEnc` 是一层访问控制：每课程独立的 32 位 hex，必须先从课程中间页 HTML 里抠出来（`user.js:249-262`），不能凭空构造。

**能不能拿来当「学习通题目信息获取接口层」**
- **不能**，它没有题目获取能力，一行题目解析代码都没有。
- 但它是本批**最好的「作业清单接口层」样本**：`courseId/classId/cpi → workEnc → work/list（分页）→ 作业条目` 这条链路完整、参数齐全、有文档、有风控参数。若要做「列出课程下所有作业，再逐条取题目」，这一层可以直接复用，把 `li[data]` 的详情页 URL 交给 `chaoxing-work-export`（DOM 解析）或 `xxt`（接口）去取内容。

**优点**
- 接口文档质量高，且与代码逐行对得上，`workEnc`、分页、过期判定这些坑都写清楚了。
- 抓取链路完整且参数来源明确：`API.md:220-230` 有一张「关键参数来源表」，把 `courseId/classId/cpi/workEnc/workId/answerId` 的来源逐个标出。
- 状态归一化做了繁简兼容（平台混用「待互評/待互评」），并用「`.time` 元素消失」而不是 class 变化来判过期——这是踩过坑的正确做法。
- 工程细节到位：URL 协议白名单（`safeUrl`，`user.js:179-185`）、HTML 转义（`escText`/`escAttr`）、纯数字 ID 校验（`isValidId`）、跨会话缓存与自动刷新节流。

**局限 / 坑**
- **与「题目获取」需求不匹配**：只到作业标题/状态层，题目内容完全缺失。
- 无 License 兼容问题（GPL-3.0），但代码是「作者 + AI 助手」风格的单文件，函数间耦合高，抽出可复用模块需手工拆。
- 解析层用 `DOMParser` 依赖具体类名（`.overHidden2`、`.status`、`.time`），学习通改版即失效；无测试覆盖，改版后只能靠用户反馈发现。
- 需要油猴环境（`GM_xmlhttpRequest` 绕跨域），不能在 Node/服务端直接跑；要移植到服务端得换 `fetch` + Cookie 注入。
- `API.md` 记录的 `mooc2/work/task` 详情页接口脚本里并未使用，属「文档有、代码无」，不要误以为它取过详情。
- 强风控风险：作者自己写明可能触发验证码甚至账号异常。

## 结论

**与「题目信息获取」需求不契合，但可作为作业清单接口层的参考实现。** 它把「课程列表 → workEnc → 作业列表（分页）→ 状态/截止时间」这条链路跑通并文档化，接口 URL 与参数都真实可用；但它止步于作业元数据，既不进详情也不解析题目，更不涉及任何字体反爬。若目标是拿到题目，正确的组合是：用本项目的接口层列出作业与详情页 URL，再用 `chenhuilin2/chaoxing-work-export` 的 DOM 提取器解析题目。
