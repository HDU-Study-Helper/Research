# chenhuilin2/chaoxing-work-export

> 本卡片基于 `repos/chaoxing-work-export` 实际 TypeScript 源码（`src/` 共 10,534 行，其中 1,687 行为内置字体解码表）与 `docs/` 下两份真实页面诊断报告核对；所有选择器与行号可复查。该仓库**不封装任何学习通 HTTP 接口**，全仓唯一的网络请求是导出 Word 时下载图片。

| 项 | 内容 |
|---|---|
| 仓库地址 | https://github.com/chenhuilin2/chaoxing-work-export |
| Star | 35（2026-10 抓取） |
| 主语言 | TypeScript（构建产物为单文件 userscript） |
| License | GPL-3.0-only |
| 最近提交 | 2026-10-11（`2474dc2 v3.0.25：切换章节自动提取`，`package.json` version 3.0.25） |
| 项目类型 | 只读信息获取（浏览器内 DOM 提取 + 导出），含导航性点击（切章节/切任务卡），**不提交答案** |
| 与「信息获取」需求契合度 | ★★★★★ |
| 代码规模 | 118 文件；`src/` 10,534 行 TS、`tests/` 4,240 行（24 个 `*.test.cjs`）；另有 `dist/` 构建产物 9,395 行与 `old-version/` 归档 3,318 行 |

## 一句话定位

学习通**作业 / 考试 / 章节测验 / 练习页面**的浏览器端题目提取器：把已渲染 DOM 里的题干、选项、正确答案、我的答案、解析、错题状态抽成结构化 `Question`，按题型分组导出 Word/TXT/Markdown，并**内置 `font-cxsecret` 字体反爬解码**（`src/extractors/cxsecret-font.ts`）。

## 覆盖的信息域

| 业务域 | 支持 | 实现方式（接口/页面解析） | 备注 |
|---|---|---|---|
| 课程列表 | ❌ | — | 全仓无课程列表请求；`src/` 里唯一 `fetch` 是 `word-exporter.ts:35` 下载图片 |
| 章节与任务点 | 部分 | 只读目录树 + 点击激活：章节目录选择器 `.posCatalog_name` / `.catalog_name` / `.chapter-item` 等（`src/application/chapter-locator.ts:29-52`），任务卡栏 `#prev_tab` / `.prev_list` / `.prev_ul`（`src/application/task-tab-locator.ts:12-22`） | 能列出章节（两级：章 `.firstLayer` + 小节 `.posCatalog_name`）并自动切换，但**章节任务点完成状态、视频进度等不读** |
| 作业列表/详情 | 部分 | **无列表接口**；只对「当前已打开的作业/考试页」做 DOM 提取（`src/extractors/timu-extractor.ts:119-148`） | 支持多页翻页靠页面自身；不枚举课程下的作业清单 |
| 考试安排 | ❌ | — | 只处理「已打开的考试/试卷批阅页」的题目，不读考试时间安排 |
| 通知 | ❌ | — | — |
| 课程资料 | ❌ | — | — |
| 课表 | ❌ | — | — |
| 云盘 | ❌ | — | — |
| 消息/IM | ❌ | — | — |

## 关键接口（从代码提取，注明文件:行）

> 本项目是 DOM 提取器，下表「URL / 路径」列对 DOM 项填 CSS 选择器，对网络项才填 URL。

| 用途 | 方法 | URL / 路径 | 关键参数 | 出处 |
|---|---|---|---|---|
| 作业/答题页题目容器 | DOM | `.TiMu.newTiMu`、`#ZyBottom .TiMu`、`.singleQuesId`、`.questionLi`、`.mark_item` | `qid` / `data` / `id` 上的题号 | `src/extractors/timu-extractor.ts:23`、`:123-148` |
| 分组题型标题 | DOM | `h3.newTestType`（`.aiArea` 内或前一个兄弟节点） | `data-question-type` | `src/extractors/timu-extractor.ts:101-117` |
| 题干 | DOM | 分层定位 `.Zy_TItle` / `.fontLabel` / `.qtContent` 等（`STEM_CONTAINER_SELECTORS`） | 剔除 `.newZy_TItle` 题型标记与 `i.fl` 题号 | `src/extractors/question-stem.ts:11-37`；真实结构见 `docs/chapter-quiz-diagnosis.md:38-46` |
| 选项 | DOM | `.Zy_ulTop.qtDetail > li`、`.Zy_ulTop > li`、`.answerBg`、`.option-list > li`；跨容器兜底 `li[qid="…"]` | `qid`、`data`（选项字母 A/B/C/D） | `src/extractors/timu-extractor.ts:15-20`、`:46-92` |
| 正确答案 | DOM | `.mark_answer .mark_key .colorGreen .stuAnswerContent`、`.newAnswerBx .correctAnswerBx .answerCon`、`.correctAnswerContent` 等 10 个候选 | 取「第一个内容非空」的匹配 | `src/extractors/common-answer.ts:12-23`、`:64-87` |
| 我的答案 | DOM | `.mark_answer .mark_key .colorDeep`、`.newAnswerBx .myAnswerBx .answerCon` 等；再兜底 `input[type=text]` / `textarea` / `[contenteditable]` | — | `src/extractors/common-answer.ts:25-35`、`:89-116` |
| 答案解析 | DOM | `.newAnswerBx .answerKeyBx .answerCon`、`.mark_answer .mark_analysis`、`.answerAnalysis` 等 | — | `src/extractors/common-answer.ts:37-48`、`:118-120` |
| 批阅结果推断答案 | DOM | `.marking_dui` / `.marking_dui_true` / `[aria-label*="答案正确"]`；出现 `.marking_cuo` / `.marking_bandui` 即判非全对 | 无「正确答案」文本时用「我的答案」回填 | `src/extractors/common-answer.ts:133-199` |
| 试卷批阅页题目 | DOM | `.mark_item .questionLi`，选项 `.mark_letter > li` / `.answerBg` | 题型 `.type_tit` | `src/extractors/mark-item-extractor.ts:13-25` |
| 章节测验/通用题块 | DOM | `.questionLi` | — | `src/extractors/question-li-extractor.ts:13-21` |
| 通用练习页兜底 | DOM | `[data-question-id]`、`.question-item`、`.TiMu` 等 | — | `src/extractors/generic-exercise-extractor.ts:23-25` |
| 题型判定 | DOM 文本 + 属性 | 正则匹配「单选/多选/填空/判断/简答」；兼容数字 `0-4` | `typeName`、`data-question-type` 属性 | `src/extractors/question-type.ts:4-21`、`:36-61` |
| 页面/章节标题 | DOM | `#prev_title` / `.prev_title`（读 `title` 属性）→ `.mark_title`、`.newTestTitle`、`.TestTitle_name` … | — | `src/extractors/page-context.ts:3-35` |
| 字体反爬解码 | 内联 `@font-face` + 字形哈希查表 | 作用域 `[class*="cxsecret"]`；`@font-face{src:url(data:…;base64,…)}` | `sha1(glyf[gid])[:4]` → 汉字码位，二分查 20,902 字表 | `src/extractors/cxsecret-decoder.ts:25-31`、`:69-129`；`src/extractors/cxsecret-font.ts:283-320` |
| 跨子域 iframe 回传 | `postMessage` | 逐层 `window.parent.postMessage`，深度上限 5 | 校验 `protocolVersion` 与 `chaoxing.com` 域 | `src/infrastructure/frame-bridge.ts:63`、`docs/chapter-quiz-diagnosis.md:193-204` |
| 图片嵌入 Word | GET | 题目图片的原始 URL（同源/可 CORS） | `fetch(url, {mode:'cors'})`，10s 超时，非图片则占位 | `src/exporters/word-exporter.ts:28-45` |

## 登录与会话

- 登录方式（账号密码 / 短信 / 扫码 / cookie 导入）：**不自带登录**。以油猴脚本形式注入，复用浏览器里已登录的 `chaoxing.com` 会话；`@grant none`，`@match *://chaoxing.com/*` 与 `*://*.chaoxing.com/*`（`src/userscript.meta.txt:13-17`）。
- 是否 AES 加密、密钥：**无**。不做登录，故无任何加密/密钥逻辑（`src/` 中无 AES/DES 相关代码）。
- 会话持久化方式：不处理 Cookie；本地只存设置与导出历史，走 `localStorage` 封装（`src/infrastructure/safe-storage.ts`、`settings-repository.ts`、`history-repository.ts`）。
- 关键文件：`src/userscript.meta.txt`（注入范围）、`src/infrastructure/frame-bridge.ts`（多层 iframe 通信）、`src/application/extraction-service.ts`（多文档候选合并）、`src/extractors/cxsecret-*.ts`（字体解密）。

## 架构与工程质量

- 目录结构：六层清晰分层 —— `domain/`（`Question`、`ExtractionResult`、`Settings`）、`extractors/`（各页面适配器 + 富文本）、`application/`（提取编排、章节/任务卡定位）、`exporters/`（docx/txt/md）、`infrastructure/`（存储、iframe、下载）、`ui/`（Shadow DOM 面板）。无打包器，用 TypeScript AMD 输出 + 自研小运行时打成单文件 userscript（`readme.md:59`）。
- 依赖：运行时仅 `@require https://unpkg.com/docx@8.5.0/build/index.umd.js`（`src/userscript.meta.txt:15`）；开发依赖 `typescript 5.8`、`eslint 9`、`prettier`、`linkedom`（`package.json:24-32`）。
- 测试：24 个 `*.test.cjs`、约 173 个 `test()` 用例，用 `node --test` 跑，`tests/fixtures/cxsecret-quiz.ttf` 是**真实抓取的混淆字体**；另有 `npm run test:browser` 可选浏览器冒烟测试（`package.json:8-21`、`readme.md:61-71`）。
- 文档质量：**本批最高**。`readme.md` 完整；`docs/chapter-quiz-diagnosis.md` 是一份 276 行的真实逆向诊断报告，含四层 iframe 链路表（`:27-32`）、单题真实 DOM（`:38-66`）、字体机制实测数据（`:104-143`）、解码成功率交叉验证 83/83 与 154/154（`:160-167`）、内置表体积取舍（`:178-188`）；`docs/chapter-exercise-scan.md` 另含 A 组 P0 缺陷清单与快照采集脚本。
- 明确的已知边界（作者自述）：`docs/chapter-quiz-diagnosis.md:207-218` 指出「答题前视图没有答案」，答案/解析只在提交后或已完成预览视图出现；`readme.md:95-97` 声明只在本地解析、不上传数据。

## 可复用性评估

**抓到的字段**
- 单题模型（`src/domain/question.ts:62-76`）：`id`、`number`（题号）、`type`（`single-choice`/`multiple-choice`/`fill-blank`/`true-false`/`short-answer`）、`typeMeta`（页面原文题型如「【单选题】」）、`stem`、`options[{key, content}]`、`correctAnswer`、`userAnswer`、`analysis`、`isWrong`、`source{extractor, pageUrl, selector}`、`chapterId`、`chapterTitle`。
- 富文本（`:29-49`）：每个字段都是 `RichPart[]` —— `text`（带 `bold`/`italic`/`subScript`/`superScript`）、`image`（`url` + `alt`）、`break`（换行），即**图片、上下标、粗斜体都能保留**。
- 统计维度（`:80-87`）：`total`、`wrong`、`withCorrectAnswer`、`withUserAnswer`、`withAnalysis`、`byType`。
- 结果模型（`:96-114`）：`title`、`sourceUrl`、`extractor`、`extractedAt`，多章节时 `chapters[]` 各自带 `label`/`group`（两级目录「第 1 章」+「1.1」）。

**是否有字体加密 / 反爬**
- **有，且已实现解码**。学习通把题干/选项里的汉字换成备用码位，再用内联 `font-cxsecret` 字体把码位画成真字轮廓，`textContent` 读出是乱码（如「中悢共产党悤史上」）。
- 破解原理（`src/extractors/cxsecret-font.ts:1-14`、`:283-320`）：子集字体 `glyf` 表逐字节保留源字形，故 `sha1(glyf[loca[gid]:loca[gid+1]])[:4]` 可反查真实汉字；内置表覆盖 U+4E00–U+9FA5 共 20,902 字、实测零冲突。
- **映射每页随机**（`docs/chapter-quiz-diagnosis.md:132-145`：两份快照重叠 46 个码位，一致 0 / 不一致 46），所以静态「码位→汉字」表无效，必须按页面实时算。实现按 `[class*="cxsecret"]` 作用域生效（`cxsecret-decoder.ts:156-184`），避免误改作用域外的同码位正文。
- 其它反爬：`docs/chapter-quiz-diagnosis.md:193-204` 提到跨子域 iframe 用 `postMessage` 逐层回传；无验证码/风控对抗逻辑（因为全部请求都由浏览器自己发出）。

**能不能拿来当「学习通题目信息获取接口层」**
- 作为**「浏览器内页面提取层」**：**可以，是本批 6 个里最强的一个**。它同时具备「题干+选项+答案+解析+错题+富文本+字体解密+多层 iframe+章节批量遍历」，且接口是纯函数式的 `QuestionExtractor`（`src/extractors/contracts.ts:15-20`），新页面类型只需加一个适配器（`docs/adding-extractor.md`）。
- 作为**「HTTP 接口层」**：**不行**。它没有封装任何学习通接口，无法在服务端/无头环境批量拉取；必须由用户先手工打开目标页面。
- 正确用法：把它当「拿到页面之后的解析器 + 反爬解密器」，URL/入口由别的项目（如 `xxt` 的自测详情页、`ChaoxingHomeworkSpider` 的作业 URL）提供，或自己补一层列表接口。

**优点**
- 字体反爬是**完整可运行的实现**，不是片段：自带 base64 解码、SHA-1、sfnt/loca/glyf/cmap 解析、二分查表、作用域判定，且有真字体 fixture 与 83/83 交叉验证。
- 答案提取做了大量真实场景兜底：同一选择器下取「第一个非空」（避开「正确答案：」空标签，`common-answer.ts:50-75`）、批阅页无答案文本时按 `.marking_dui` 回填（`:133-199`）、选项被挪出题目容器时按 `qid` 跨容器找回（`timu-extractor.ts:46-92`）。
- 渲染竞态处理得比同类项目细：连续多帧指纹一致才收工、选择题缺选项不算完整、超时返回「最丰富的一帧」（`extraction-service.ts:140-186`）。
- 工程化完整：typecheck + lint + 173 个单测 + 浏览器冒烟 + 构建校验（`npm run validate`）。

**局限 / 坑**
- **强依赖 DOM 类名**，学习通改版即失效。仓库自己的两份文档就是两次踩坑记录：`chapter-exercise-scan.md:112-124` 记录题干选择器 `.qtContent` 落空导致静默丢题干；`chapter-quiz-diagnosis.md:70-91` 记录 `.fontLabel` 未覆盖导致整页 0 题。
- **只处理「当前打开的页面」**，没有作业/考试列表接口，无法枚举某课程下全部作业；多章节批量是靠点击左侧目录树实现的（`chapter-locator.ts:85-118`），本质是模拟用户操作。
- 含**导航性写操作**：会 `click()` 章节目录项与任务卡（`chapter-locator.ts:116-118`、`task-tab-locator.ts:97-99`）。这不提交答案，但会在页面上触发 `getTeacherAjax` 等真实请求；若用于「纯只读」，需接受这类导航副作用。
- 未提交的答题页**拿不到答案**（`docs/chapter-quiz-diagnosis.md:207-218`），必须已提交/已批阅视图。
- GPL-3.0-only，闭源集成有传染风险。
- 体积换覆盖率：内置解码表 base64 约 163 KB（`docs/chapter-quiz-diagnosis.md:178-188`），gzip 基本无效。
- 未实现：考试安排、通知、课程资料、课表、云盘、消息。

## 结论

**这 6 个项目里唯一真正做到「题目内容全字段 + 字体反爬解密」的一个，应作为题目解析层的首选参考或直接复用。** 它的定位是「浏览器内的提取器」而非「接口层」：不能脱离已登录页面工作，也没有任何学习通接口封装。若最终目标是只读地获取作业/考试题目，建议把本项目的 `extractors/`（尤其 `cxsecret-*` 与 `common-answer.ts`）作为解析内核，另配一个负责「列出作业/考试 → 拿到详情页 URL」的接口层。**不做自动答题，也不提交任何作答。**
