# ltxhhz/getChaoXingTopic

> 本卡片基于 `repos/getChaoXingTopic` 全部 6 个 JS 文件（合计 399 行）与 `readme.md` 核对。**仓库内没有任何 HTTP 请求代码**：它的获取方式是「手机模拟器抓包 → 把响应体存成 HTML → 在浏览器控制台跑 `export.js` 抠 DOM → 粘贴成 JSON」，属于**半手工**流程，不是自动化爬虫。

| 项 | 内容 |
|---|---|
| 仓库地址 | https://github.com/ltxhhz/getChaoXingTopic |
| Star | 35（2026-10 抓取） |
| 主语言 | JavaScript（浏览器控制台脚本 + Node 脚本），仓库标 HTML |
| License | **无 License 文件** |
| 最近提交 | 2025-12-15（元数据）；仓库内 git 只有 1 个提交 `3347fef sth`，时间 2023-01-01 —— **两者不一致，未能确认哪个是真实最近提交** |
| 项目类型 | 只读信息获取（**手工抓包 + DOM 提取** + JSON 合并 + 导出 Word） |
| 与「信息获取」需求契合度 | ★★☆☆☆（字段最全，但零自动化） |
| 代码规模 | 27 文件；7 个 JS 共 399 行（`2docx.js` 186、`export2.js` 56、`2p.js` 46、`index.js` 41、`test.js` 29、`export1.js` 23、`export.js` 18）；另含 2 个字体文件（`SourceHanSans-Normal.ttf` 32 MB、`SourceHanSansCN-Normal.otf` 8 MB）、`table.json`（439 KB）、4 份题目 JSON 与 9 张操作截图 |

## 一句话定位

一个「考试题目导出 Word」的**手工流水线**：在安卓模拟器里用 HttpCanary 抓学习通「查看试卷详情」的响应体，存成 HTML 后在浏览器控制台跑 `export.js` 把题目/选项/答案抠成对象，粘进 `topic1.json`，再由 `index.js` 合并去重到 `topic.json`，最后 `2docx.js` 生成 `output.docx`。

## 覆盖的信息域

| 业务域 | 支持 | 实现方式（接口/页面解析） | 备注 |
|---|---|---|---|
| 课程列表 | ❌ | — | — |
| 章节与任务点 | ❌ | — | — |
| 作业列表/详情 | ❌ | — | 只处理「考试」，不处理作业 |
| 考试安排 | ❌ | — | 不读考试时间安排，只处理「已考完的试卷详情」 |
| 考试题目/答案 | ✅（手工） | 抓包保存的响应体 HTML，在浏览器控制台用 `export.js` / `export2.js` 抠 DOM | **必须先在 App 里把考试做完**（`readme.md:30`：「必须做完，对不对无所谓」） |
| 通知 | ❌ | — | — |
| 课程资料 | ❌ | — | — |
| 课表 | ❌ | — | — |
| 云盘 | ❌ | — | — |
| 消息/IM | ❌ | — | — |

## 关键接口（从代码提取，注明文件:行）

> 本项目**没有接口调用代码**。下表是它实际使用的「页面解析入口」，全部是浏览器控制台里的 DOM 选择器；`readme.md:11-47` 描述了手工步骤。

| 用途 | 方法 | URL / 路径 | 关键参数 | 出处 |
|---|---|---|---|---|
| 题目列表容器（移动端试卷详情 H5） | DOM | `div.swiper-pages.swiper-container > div.swiper-wrapper` 的子元素，每个子元素 = 一道题 | — | `export.js:2` |
| 答案 | DOM | `.greenColor` 的 `innerText` | — | `export.js:6` |
| 题型 | DOM | `.stemGray` 的 `innerText`，正则 `\((.+题)/` 取括号内 | 产出如「单选题」「多选题」「判断题」 | `export.js:7` |
| 题干 | DOM | `.Picdiv` 的 `innerText` | — | `export.js:8` |
| 选项 | DOM | `.optionDiv > .optionCon > .ptag` 逐个 `innerText` | — | `export.js:9` |
| 判断题答案归一 | 正则 | 对答案文本取「对」或「错」（源码正则为「对」竖线「错」的字符组，见 `export.js:15`） | 判断题无选项 | `export.js:14-15` |
| 旧版页面：题目块 | DOM | `.TiMu` | — | `export1.js:7`、`export2.js:1` |
| 旧版页面：题干 | DOM | `.Zy_TItle > div > div:nth-child(1)`（`export1.js`）/ `.Zy_TItle > div`（`export2.js`，再从 `【题型】` 前缀切题型） | — | `export1.js:9`、`export2.js:2-3` |
| 旧版页面：答案 | DOM | `.Py_answer` 的 `span:nth-child(1)`，正则 `：\s?(\S+)$` 取值 | — | `export1.js:10` |
| 旧版页面：选项 | DOM | `.Zy_ulTop` 子元素（`export1.js`）/ `ul > li > a`（`export2.js`，把答案字母映射成选项文本） | — | `export1.js:12`、`export2.js:13-14` |
| 旧版页面：填空/简答答案 | DOM | 填空 `.Py_tk > div` 或 `div.Py_answer > span.font14`；简答 `.Py_answer > span` | — | `export2.js:5-10` |
| 字体反爬解码（片段） | 内联 `@font-face` + 字形哈希 | `style:contains(font-cxsecret)` → base64 → Typr 解析 → 对 U+4E00–U+9FA6 逐字算 `md5(JSON.stringify(glyphToPath)).slice(24)` 查表 | 表来自 `GM_getResourceText('Table')` | `export2.js:23-57` |
| 内置字体哈希表 | 数据 | `table.json`：8 位 hash → 十进制码位，共 **20,906** 条 | 与 `export2.js:34` 的 `.slice(24)`（8 位 hex）对应 | `table.json` |
| JSON 合并去重 | Node | `index.js` 把 `topic1.json` 按题型并入 `topic.json`，用 `topic.index[]` 题干数组去重 | 输出「新增 N 条 / 已存在 M 条」 | `index.js:16-41` |
| 导出 Word | Node | `2docx.js` 用 `docx` 库按题型分章、题干编号、选项缩进、答案加粗 | 输出 `output.docx` | `2docx.js:14-186` |

## 登录与会话

- 登录方式（账号密码 / 短信 / 扫码 / cookie 导入）：**在手机模拟器里手动登录学习通 App**，再用 HttpCanary 抓包。仓库不处理登录（`readme.md:5-8` 建议用 Android 7 以下虚拟机，因为高版本不信任用户级证书）。
- 是否 AES 加密、密钥：**无**（不做登录）。
- 会话持久化方式：**不持久化**。每次靠抓包拿到响应体，手工存文件（`readme.md:33-36`）。
- 关键文件：`export.js`（新版移动端试卷详情解析）、`export1.js` / `export2.js`（旧版页面解析，含字体解密片段）、`index.js`（合并去重）、`2docx.js`（Word 导出）、`table.json`（字体哈希表）。

## 架构与工程质量

- 目录结构：**无工程结构**，7 个平铺脚本各做一件事，靠人工在中间搬运文件：`export.js`（控制台）→ `topic1.json`（手工粘贴）→ `index.js`（合并）→ `topic.json` → `2docx.js`（出 Word）。`test.js` 是数据格式迁移脚本（把 `topic2.json` 的 `title/options/ans` 改名为 `question/option/answer`，`:12-29`）；`2p.js` 生成可粘贴到网页题库的 HTML 片段（`:16-46`）。
- 依赖：`colors`、`jsonfile`、`docx@7`（`package.json`）。**注意**：`export.js`/`export2.js` 是给浏览器控制台用的，依赖 jQuery（`$`）、Typr.js 与油猴 API `GM_getResourceText`，这些**仓库都没有提供**。
- 测试：**无测试**（`package.json` 的 `test` 脚本是 `exit 1`）。
- 文档质量：`readme.md` 是**图文操作手册**（9 步 + 9 张截图），能照着做；但没有接口说明、没有字段说明、没有说明 `whatttf()` 该怎么加载依赖。
- 数据资产：`topic.json` 已含 364 条（单选 165 / 多选 98 / 判断 101），`近代史.json` 另有 4 组（含一个 `不存在` 分类），`topic2.json` 363 条原始记录，可作为「字段设计」参考。

## 可复用性评估

**抓到的字段**
- `export.js` 产出（按题型分组，`export.js:10-17`）：`{question, option?: string[], answer}`，题型作为分组键（`单选题`/`多选题`/`判断题`）。判断题不带 `option`。
- 仓库内 `topic.json` 的实际结构：`{index: [题干...], 单选题: [{question, option: {A,B,C,D}, answer}], 多选题: [...], 判断题: [...]}`。多选题的 `option` 是对象（字母→文本），不是数组，与 `export.js` 产出的数组格式**不一致**，说明数据来自不同脚本/不同时期。
- 无：解析/解析文本、我的答案、得分、错题标记、题号、分值、章节。

**是否有字体加密 / 反爬**
- **有**，而且是本批里唯一**自带字体文件与哈希表**的项目：`SourceHanSans-Normal.ttf`（32 MB）、`SourceHanSansCN-Normal.otf`（8 MB）、`table.json`（20,906 条 8 位 hash → 码位）。
- 解密片段 `whatttf()`（`export2.js:23-57`）：从 `<style>` 里取 `font-cxsecret` 的 base64 → `Typr.parse` → 对每个汉字 `Typr.U.codeToGlyph` + `glyphToPath` → `md5(JSON.stringify(path)).slice(24)` → 查 `Table` → 逐字替换并移除 `.font-cxsecret` 类。
- **未验证能否直接运行**：`whatttf()` 依赖 jQuery、Typr.js 和油猴 `GM_getResourceText('Table')`，仓库既没引入这些库，也没提供油猴脚本头；它显然是从别的油猴脚本里摘出来的片段。且 `table.json` 的键是 8 位数字串，而 `.slice(24)` 是 8 位 hex 字符串，**两者是否同一种哈希未验证**（若表键是 hex 则会命中，若表键是十进制数字则不会）。
- 另一层「反爬」是平台侧的：必须先在 App 内完成考试才能看到「试卷详情」，本质是权限而非技术对抗。

**能不能拿来当「学习通题目信息获取接口层」**
- **不能**。它没有任何请求代码、没有登录、没有自动化：每一次取数都要人工抓包 + 人工粘贴 JSON。
- 可作为**字段模型与 Word 排版**的参考（`2docx.js` 的题型分章、题号编号、选项缩进、答案加粗写得挺完整），以及**字体哈希表**的一个样本（`table.json` + 两个思源黑体源文件）。
- 若要用它的字体表，建议改用 `chenhuilin2/chaoxing-work-export` 的实现：那边是按 `glyf` 原始字节算 `sha1[:4]`、自带 sfnt 解析、有真字体 fixture 与 83/83 交叉验证，比这里的 jQuery+Typr 片段可靠。

**优点**
- **字段最贴近「题库」形态**：题干、选项（按字母）、答案三件套齐全，且已按题型分组、有去重索引（`index.js:16-38`），`topic.json` 里已有 364 条真实数据。
- 自带字体源文件与 20,906 条哈希表，是研究 `font-cxsecret` 的现成素材。
- `2docx.js` 的 Word 排版（`Heading1` + `questions` + `options` + `answer` 四套 paragraphStyle，`2docx.js:18-76`）可直接复用到「导出试卷」场景。
- 操作手册详细，非开发者也能照做。

**局限 / 坑**
- **零自动化**：整个流程靠人肉搬运 4 次（抓包→存文件→跑控制台脚本→粘贴 JSON），无法批量、无法定时。
- **前提是「考试必须做完」**（`readme.md:30`）——这是与「只读获取题目」需求最冲突的一点：它拿的是**考后回看**数据，考前的题目拿不到。而且它要求你实际参加考试，属于「先答题再看答案」。
- `whatttf()` 依赖缺失（jQuery/Typr/`GM_getResourceText`），**照抄跑不起来**；`table.json` 与代码的哈希口径是否一致未验证。
- 数据格式不统一：`export.js` 产出 `option: string[]`，`topic.json` 里是 `option: {A:…}`，`2docx.js` 只好两种都兼容（`2docx.js:126-141`）；`test.js`/`2p.js` 又假设第三种（`title/options/ans`）。
- 无 License、无测试、无维护（git 仅 1 个提交）、单文件脚本无模块化。
- 仓库体积 40 MB+（两个思源黑体），clone 成本高。
- 只覆盖考试，不覆盖作业/章节测验。

## 结论

**「考后试卷导出 Word」的手工方案，不能作为题目信息获取接口层。** 它的字段设计（题干/选项/答案 + 题型分组 + 去重索引）和 Word 排版值得借鉴，也自带了一份字体反爬素材；但获取环节完全依赖人工抓包与粘贴，且要求「先把考试做完」，与「只读、自动化地获取作业/考试题目」的目标相冲突。若只需要字体哈希表或 Word 导出排版，可单独取用；取数能力应另找 `chenhuilin2/chaoxing-work-export`（DOM 提取 + 字体解密）或 `notnotype/xxt`（自测题库接口）。
