# notnotype/xxt

> 本卡片基于 `repos/xxt` 的唯一实现文件 `main.py`（529 行）与 5 个测试文件（250 行）逐行核对。它是**纯 HTTP 接口**方案：不解析 DOM 页面结构、不驱动浏览器，靠「启动自测 → 读取试卷详情页」拿到含答案的题目页，再按 XPath 抽题干/选项/答案。

| 项 | 内容 |
|---|---|
| 仓库地址 | https://github.com/notnotype/xxt |
| Star | 272（2026-10 抓取） |
| 主语言 | Python 3.10+ |
| License | GPL-3.0 |
| 最近提交 | 2026-07-14（`1ecc217 Merge pull request #28 from liuwanwan1/main`） |
| 项目类型 | 只读信息获取（HTTP 接口），但含一次**状态写操作**：`selftest/start-test?...&reset=true` 会创建/重置一次自测（**不提交答案**） |
| 与「信息获取」需求契合度 | ★★★★☆（题目 + 选项 + 答案齐全，但仅限「已开通自测」的课程） |
| 代码规模 | 14 文件；`main.py` 529 行 + `tests/` 250 行（5 文件、14 个用例） |

## 一句话定位

学习通**「自测」题库**导出器：账号密码登录 → 列出可访问的自测课程 → 取 `classId`/`cpi` → 遍历自测目录拿 `examId` → 请求 `exam/phone/look-detail`（自带正确答案的试卷详情页）→ XPath 解析题干、A–F 选项、答案 → 导出 JSON/TXT/XLSX。

## 覆盖的信息域

| 业务域 | 支持 | 实现方式（接口/页面解析） | 备注 |
|---|---|---|---|
| 课程列表 | 部分（仅自测课程） | `GET https://exm-mayuan-ans.chaoxing.com/selftest/courses?fid={fid}`，XPath `//ul[@class="infoList"]/li/@id` 与 `/li/div/p/span/text()`（`main.py:246-257`） | 只列「开通了自测」的课程；`fid` 从 Cookie 取（`:248`） |
| 章节与任务点 | 部分（自测目录） | `GET https://exm-mayuan-ans.chaoxing.com/selftest/chapter-test?...`，XPath `//div[@class="topicList"]/ul[@class="con"]/li/@id`（`:285-292`） | 只拿自测的 `dirid` 列表，不是课程章节目录树 |
| 作业列表/详情 | ❌ | — | 只做「自测」，不做作业 |
| 考试安排 | ❌ | — | 读的是考试式试卷详情，但不读考试时间/安排 |
| 考试题目/答案 | ✅ | `GET .../selftest/start-test` 拿 `examId`/`examAnswerId` → `GET .../exam/phone/look-detail` 解析 `.zm_box.bgColor` 与 `.zr_bg`（`:206-239`、`:78-131`） | **这是本项目核心**，见下 |
| 通知 | ❌ | — | — |
| 课程资料 | ❌ | — | — |
| 课表 | ❌ | — | — |
| 云盘 | ❌ | — | — |
| 消息/IM | ❌ | — | — |

## 关键接口（从代码提取，注明文件:行）

| 用途 | 方法 | URL / 路径 | 关键参数 | 出处 |
|---|---|---|---|---|
| 登录 | POST | `https://passport2.chaoxing.com/fanyalogin` | 表单：`fid=-1`、`uname`、`password`（DES 加密后 hex）、`refer=https%3A%2F%2Fi.chaoxing.com`、`t=true`、`forbidotherlogin=0` | `main.py:294-324` |
| 学校列表 | GET | `https://i.chaoxing.com/base/cacheUserOrg` | 无参数（Cookie 会话）；返回 JSON `site[].{fid,schoolname}` | `:326-341` |
| 自测课程列表 | GET | `https://exm-mayuan-ans.chaoxing.com/selftest/courses?fid={fid}` | `fid`（学校 ID） | `:251` |
| 课程自测参数 | GET | `https://exm-mayuan-ans.chaoxing.com/selftest/mode?courseId={courseId}` | `courseId`；从 HTML 的 `//input[@name="classId"]/@value` 与 `//input[@name="cpi"]/@value` 取 `classId`/`cpi` | `:270-283` |
| 自测目录（dirid）列表 | GET | `https://exm-mayuan-ans.chaoxing.com/selftest/chapter-test?courseId=&classId=&cpi=` | `courseId`、`classId`、`cpi` | `:286-292` |
| 启动自测（拿 examId） | GET | `https://exm-mayuan-ans.chaoxing.com/selftest/start-test?courseId=&classId=&cpi=&dirid=&reset=true&protocol_v=1` | `dirid`（自测目录 ID）、`reset=true`、`protocol_v=1`；正则 `examId=(.*?)&` 与 `examAnswerId=([^&"'\s]+)` | `:206-220` |
| 试卷详情（含答案） | GET | `https://exm-mayuan-ans.chaoxing.com/exam/phone/look-detail?courseId=&classId=&examId=&examAnswerId=&protocol_v=1` | `examAnswerId` 缺失时**回落到硬编码 `'301964'`** | `:222-231` |
| 题目节点解析 | XPath | `//div[contains(@class," zm_box ") and contains(@class," bgColor ")]` | 题干 + 选项文本（选项从题干文本里用正则切） | `:81-82`、`:90-98` |
| 答案节点解析 | XPath | `//div[contains(@class," zr_bg ")]` | 按**节点顺序**与题目一一对应 | `:83`、`:113-123` |
| 选项切分 | 正则 | `(?<![A-Za-z])([A-F])\s*[.、:：]\s*` | 从题干文本切出 `{A:…,B:…}` | `:90-98` |

## 登录与会话

- 登录方式（账号密码 / 短信 / 扫码 / cookie 导入）：**账号密码**（手机号 + 密码，`--username` 参数或交互输入、`getpass` 读密码，`main.py:491-492`）。不支持扫码，不支持外部 Cookie 导入。
- 是否 AES 加密、密钥：**不是 AES，是 DES-ECB**。密钥 `b'u2oh6Vu^'`（8 字节），对密码做 PKCS7 填充后 DES-ECB 加密并转 hex（`main.py:295-299`）。这是学习通 Web 登录页自带的加密方式。
- 会话持久化方式：**不持久化**。`requests.Session` 在内存里持有 Cookie，进程退出即失效；CLI 每次运行都重新登录（`main.py:490-494`）。
- 关键文件：`main.py`（全部逻辑，单文件）。

## 架构与工程质量

- 目录结构：单文件 + 测试。`main.py` 内部分为：数据类（`Question`/`ParseReport`/`CrawlReport`，`:30-75`）→ `QuestionParser`（纯解析，`:78-131`）→ 异常体系（`XXTError`/`CourseUnavailableError`/`LoginError`/`SessionExpiredError`/`ExportError`，`:134-151`）→ `XXT` 客户端（`get`/`post` 包装、登录、课程、自测、导出，`:162-453`）→ CLI（`:455-527`）。
- 依赖：`lxml`、`requests`、`loguru`、`pycryptodome`、`openpyxl`（`requirements.txt`）。无浏览器依赖，部署极轻。
- 测试：**本批最好的一个**。5 个文件 14 个用例，全部用脱敏 HTML 夹具/桩对象，不需要真实账号（`README.md:63`）；覆盖解析器（缺答案节点、答案错位、多选选项切分、空答案 `missing_answer`）、CLI 参数、课程参数恢复路径、会话、爬取编排（`tests/test_parser.py`、`test_crawl.py`、`test_course_parameters.py`、`test_session.py`、`test_cli.py`）。
- 文档质量：`README.md` 完整（安装、三种用法、输出格式、课程范围常见问题、免责声明），且明确写了「它不会自动答题」（`README.md:3`）。
- 工程质量亮点：不静默丢数据——题目缺答案标 `missing_answer`、题目/答案节点数不一致标 `ambiguous_answer_mapping`，并以退出码 `2` 结束（`:108-131`、`:523`）。

## 可复用性评估

**抓到的字段**
- 单题（`main.py:30-38`）：`number`（序号）、`stem`（题干，已剥离选项文本）、`options`（`{A:…,B:…,…F}`，从题干文本里正则切出）、`answer`（答案节点原文，形如「正确答案：A」，**未剥离「正确答案：」前缀**）、`status`（`parsed` / `missing_answer` / `ambiguous_answer_mapping`）。
- 导出（`:361-370`）：JSON/`XLSX` 列为 `number`、`question`（=stem）、`options`、`answer`、`status`；TXT 会把 `正确答案：` 归一成 `正确答案: ` 并去掉「我的答案：」（`:383`）。
- **不抓**：答案解析、我的答案（会被去掉）、得分、题型（只从题干文本推断）、章节归属、考试时间。

**是否有字体加密 / 反爬**
- **无字体加密处理**，代码里**没有任何字体/glyph/ttf 相关代码**（全文件 grep `font`/`cxsecret` 零命中）。说明 `exam/phone/look-detail` 返回的试卷详情页是**明文文本**（至少作者遇到的是）；是否所有账号/所有页面都如此，**未验证**。
- 反爬方面几乎无处理：仅设置桌面 Chrome UA（`:165-167`）、15 秒超时（`:170`）、`raise_for_status()`；没有重试、没有并发控制、没有验证码处理。若触发风控（登录需验证码），会直接失败。
- 真正的「门槛」是资格：只能导出**开通了自测**的课程（`README.md:45`）。

**能不能拿来当「学习通题目信息获取接口层」**
- **最接近「接口层」的一个，但适用范围窄**。优点：纯 HTTP、无浏览器、无字体解密需求、字段是干净的题干/选项/答案三件套、有状态标记与退出码、有测试。缺点：只覆盖「自测」这一个入口，作业与正式考试都不支持。
- 如果目标题库恰好挂在「自测」下（很多思政/通识课的自测就是题库），它是**成本最低、最稳的取数路径**，可以直接作为接口层的内核。
- 若要扩展到作业/考试，仍需另找入口（作业：`mooc2/work/task` / `work/task-list`；考试：试卷详情接口）。

**优点**
- **原理干净**：不模拟答题、不提交答案，只是「启动一次自测拿到 examId」→「读带答案的试卷详情页」。比「提交答案再回显」的方案对账号安全得多。
- 解析器对「数据不完整」有明确态度：题目数与答案数不一致时不硬凑，而是全部标 `ambiguous_answer_mapping` 并给出诊断（`:106-131`），这比静默丢题或错位配对好得多。
- 有 14 个不依赖真实账号的测试，改版后回归成本低。
- 输出三格式（JSON/TXT/XLSX），XLSX 把 A–F 拆成独立列，便于筛选（`:392-415`）。
- 异常体系与退出码设计到位（`XXTError` 家族 + 退出码 2 表示「导出不完整」，`:510-523`）。

**局限 / 坑**
- **含写操作**：`start-test` 带 `reset=true`（`:207-208`）。从命名推断会**创建/重置一次自测作答**，服务端实际影响**未验证**；代码里没有提交答案的 POST（全文件只有登录一处 POST，`:310`），所以它不答题，但「重置自测」是否清掉已有作答记录需自行确认。
- **适用范围窄**：只支持「自测」课程（`README.md:3`、`:45`），作业、正式考试、章节测验都拿不到。
- `get_answer_url` 在拿不到 `examAnswerId` 时回落到**硬编码 `'301964'`**（`:223`）——这是从某次抓包抄来的魔法值，对其他账号/课程很可能无效，且失败时表现为「题目为空」而非明确报错。
- `examId=(.*?)&` 正则要求 `examId` 后面必须还有 `&`（`:211`），参数顺序变化时会失配。
- 答案字段保留「正确答案：」前缀，且 `我的答案：` 被 TXT 导出时直接删除（`:383`），会丢失「学生作答」信息；解析（答案解析）完全没取。
- 登录无验证码处理、无重试；Session 不持久化，批量场景需要每次登录。
- 依赖 `lxml~=4.6.2` 这类较老版本锁定（`requirements.txt`），Python 3.12 环境可能装不上。
- GPL-3.0。

## 结论

**6 个项目里唯一「纯接口 + 无字体加密 + 有测试 + 字段干净」的题库取数方案，但只覆盖「自测」入口。** 它的原理是「启动自测拿 examId → 读带答案的试卷详情页」，**不提交答案、不自动答题**；唯一的写操作是 `reset=true` 启动自测，实际影响未验证。若目标课程的题目挂在自测下，可直接作为接口层内核；若需要作业/正式考试题目，仍需补入口层（可用 `Chaoxing-Assignment-API` 或 `chaoxing-homework-checker` 拿清单与详情 URL，再用 `chaoxing-work-export` 解析）。
