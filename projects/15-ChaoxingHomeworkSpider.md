# LingzhiGod/ChaoxingHomeworkSpider

> 本卡片基于 `repos/ChaoxingHomeworkSpider` 的单文件 Python 脚本（`chaoxing_spider.py`，1,106 行）逐段核对；全部行为是 **Selenium 驱动真实 Chrome**，无任何手写 HTTP 接口调用。产出是**图片与 PDF**，不是结构化题目文本。

| 项 | 内容 |
|---|---|
| 仓库地址 | https://github.com/LingzhiGod/ChaoxingHomeworkSpider |
| Star | 1（2026-10 抓取） |
| 主语言 | Python 3.8+（推荐 3.10+） |
| License | **无 License 文件**（仓库只有 `chaoxing_spider.py`、`README.md`、`requirements.txt`） |
| 最近提交 | 2025-12-12（`28dd291 AntiDMTA :)`） |
| 项目类型 | 只读信息获取（Selenium 截图导出），**但含 DOM 点击写操作**（见「局限 / 坑」） |
| 与「信息获取」需求契合度 | ★★☆☆☆（能拿到题目"画面"，拿不到题目"字段"） |
| 代码规模 | 3 文件；`chaoxing_spider.py` 1,106 行 |

## 一句话定位

一个「把整份作业截成长图再按题切成图片、最后合成 PDF」的 Selenium 脚本：复用本地 `cx_session.json` 的 Cookie 打开课程作业列表，逐份作业进详情页，克隆出 `#fanyaMarking` 题目区域、插分隔线、用 CDP 截整页长图，按 DOM 坐标切成一题一图并合成 `*_all_questions.pdf`。

## 覆盖的信息域

| 业务域 | 支持 | 实现方式（接口/页面解析） | 备注 |
|---|---|---|---|
| 课程列表 | ❌ | — | 用户手工输入「作业列表页 URL」或「课程主页 URL」（`chaoxing_spider.py:1032-1039`） |
| 章节与任务点 | ❌ | — | — |
| 作业列表/详情 | ✅（列表 + 详情截图） | 列表：`iframe#frame_content-zy` 取 src 后逐页解析 `div.bottomList ul li[onclick*='goTask']`（`:162-176`、`:195-235`）；详情：整页截图 | 详情只出图，**不解析题干/选项/答案文本** |
| 考试安排 | ❌ | — | 只处理作业，`is_work_list_url` 仅匹配 `mooc2/work/list`（`:152-160`） |
| 通知 | ❌ | — | — |
| 课程资料 | ❌ | — | — |
| 课表 | ❌ | — | — |
| 云盘 | ❌ | — | — |
| 消息/IM | ❌ | — | — |

## 关键接口（从代码提取，注明文件:行）

> 本项目**没有 HTTP 接口层**，全部是 Selenium DOM 操作；下表「URL / 路径」列填选择器或 CDP 命令。

| 用途 | 方法 | URL / 路径 | 关键参数 | 出处 |
|---|---|---|---|---|
| 判断输入是否已是作业列表页 | 字符串匹配 | URL 含 `mooc2/work/list` 或 `mooc-ans/mooc2/work/list` | — | `chaoxing_spider.py:152-160` |
| 定位作业列表 iframe | Selenium | `iframe#frame_content-zy` 的 `src` | — | `:162-176` |
| 总页数 | 正则 | 作业列表页 HTML | `$("#page").paging({ … pageNum: N` | `:178-193` |
| 作业列表条目 | Selenium | `div.bottomList ul li[onclick*='goTask']` | `data` 属性 = 详情页 URL | `:205-235` |
| 条目字段 | Selenium | `div.right-content p.overHidden2`（标题）、`div.right-content p.status`（状态） | — | `:225-232` |
| 题目容器探测 | JS 注入 | `#fanyaMarking`、`div.fanyaMarking.TiMu`、`.fanyaMarking`、`.TiMu` | — | `:308-324` |
| 上下文切换 | Selenium | 外层 → 逐层 `switch_to.frame(iframe)` 直到发现题目容器 | — | `:326-353` |
| 选项点击（展开折叠） | JS 注入 | `div.answerBg.workTextWrap` | 对每个选项 `scrollIntoView` + `click()` | `:355-370`（调用点 `:404`） |
| 页面精简 | JS 注入 | 克隆 `#fanyaMarking`/`.TiMu` 到干净 body，禁 `img`/`a` 点击、隐藏 `position:fixed/sticky` 元素 | 每题前插分隔线 | `:372-503` |
| 分隔线坐标 | JS 注入 | 分隔线元素的文档 Y 坐标 | 供按题切图 | `:505-526` |
| 整页长图（主） | CDP | `Page.enable` → `Page.getLayoutMetrics` → `Emulation.setDeviceMetricsOverride` → `Page.captureScreenshot` | `format=png`、`fromSurface=true`、`deviceScaleFactor=1` | `:553-595` |
| 整页长图（兜底） | 滚动截图 + PIL 拼接 | 多次 `save_screenshot` | — | `:597-630` |
| 按题切图 | PIL | 依据分隔线 Y 坐标裁剪 | `margin=12` | `:690-765` |
| 固定高度分页（兜底） | PIL | `SLICE_HEIGHT = 3500` | — | `:767-787`（常量 `:22`） |
| 图片合成 PDF | PyPDF2 `PdfMerger` | `*_Q*.png` → `*_all_questions.pdf` | — | `:789-813` |
| 总 PDF 合并 | PyPDF2 | 全部 `*_all_questions.pdf` → `all_homeworks_merged.pdf` | — | `:1000-1030` |
| 登录态注入 | Selenium | 按 Cookie 自带 domain 先 `driver.get("https://"+domain)` 再 `add_cookie` | 字段白名单 `name/value/domain/path/expiry/httpOnly/secure` | `:93-127` |

## 登录与会话

- 登录方式（账号密码 / 短信 / 扫码 / cookie 导入）：**Cookie 导入 + 人工登录兜底**。优先读本地 `cx_session.json`（cookies + UA + chromedriver 路径）无头访问（`:914-953`）；失败则弹出**有头 Chrome 让用户手动登录并手动进入作业列表页，按回车继续**，随后把新 Cookie 存回 `cx_session.json`（`:955-999`、`:130-139`）。
- 是否 AES 加密、密钥：**无**。不涉及账号密码接口，登录完全交给浏览器页面。
- 会话持久化方式：`cx_session.json`（明文存 Cookie 与 UA，`SESSION_FILE = "cx_session.json"`，`:21`、`:130-149`）。
- 关键文件：`chaoxing_spider.py`（全部逻辑）、`cx_session.json`（运行时生成，仓库内不存在）、`cx_homework_fanyamarking/`（输出目录，`:20`）。

## 架构与工程质量

- 目录结构：**单文件脚本**，按功能分块：通用配置/日志 → Chrome 驱动与 Cookie → 作业列表解析 → `fanyaMarking` 上下文与页面精简 → 截图/切图/PDF → 单作业任务 → 登录与列表获取 → `main()`。用 `ThreadPoolExecutor(max_workers=3)` 并发处理多份作业（`:19`、`:1080-1092`）。
- 依赖：`selenium`、`webdriver-manager`（自动下 chromedriver）、`Pillow`、`PyPDF2`（`requirements.txt`）。需要本机装 Chrome。
- 测试：**无测试**。
- 文档质量：`README.md` 讲清了功能与安装，但**没有接口说明、没有输出字段说明**（因为输出是图片）；`README.md:4` 自述「AIGC提示：本项目是基于 ChatGPT5.1 模型辅助编写的」。
- 稳健性设计：CDP 截图失败回落滚动拼接（`:553-595` → `:597-630`）；按分隔线切图失败回落固定高度分页（`:815-913`）；每份作业最多重试 2 次（`:23`）；并发默认 3 并在注释里提醒「Chrome 很吃内存」。

## 可复用性评估

**抓到的字段**
- 作业列表层（结构化）：`title`（`p.overHidden2`）、`status`（`p.status`）、`url`（`li[data]`）——仅此三项（`:225-236`）。
- 作业详情层：**只有图片**（`*_Q01.png` … 与 `*_all_questions.pdf`），**没有任何题目文本、选项文本、答案字段**。题干/选项/答案只以像素形式存在。

**是否有字体加密 / 反爬**
- 从「拿到内容」的角度**天然绕过字体加密**：`font-cxsecret` 只改 `textContent` 的码位，字形轮廓是真实汉字，截图出来就是人眼可读的正确文字。这是本项目的意外优势——不需要任何解密表。
- 代价是内容不可检索、不可结构化。
- 反爬/风控方面无专门处理，靠真实浏览器 + 真实 Cookie；`README.md` 未提风控。
- **注意**：`try_click_all_choice_divs`（`:355-370`，被 `:404` 调用）会**逐个点击页面上每个选项** `div.answerBg.workTextWrap`。虽然目的是「展开折叠的选项、方便截图」，但这在学习通页面上等同于**选中答案**。若目标是「纯只读」，这是明确越界的一步：它不提交，但会改变页面作答状态（若页面有自动保存草稿，可能落库）。

**能不能拿来当「学习通题目信息获取接口层」**
- **不能**。三个硬伤：①输出是图片/PDF，没有可编程消费的题目数据；②没有任何 HTTP 接口封装，全靠 Selenium 驱动浏览器，速度慢、资源重、无法水平扩展；③登录靠人工扫码/手动进入页面。
- 唯一可复用的部分是「作业列表分页解析」（`:195-235`）与「CDP 整页长图 + 按 DOM 坐标切图」（`:553-595`、`:690-765`）这两段工程技巧。前者可作 DOM 解析参考，后者适合做「题目留档/打印」而不适合做数据获取。

**优点**
- 端到端可用性高：自动装 chromedriver、自动复用会话、失败重试、并发、进度打印、可选跳过作业，交互流程完整（`:1032-1106`）。
- 截图链路扎实：CDP 长图 + DOM 坐标按题切图，比固定高度切更贴合题目边界；两级兜底（滚动拼接、固定高度分页）保证不空手而归。
- 「页面精简」思路干净：只把 `#fanyaMarking`/`.TiMu` 克隆到干净 body，隐藏 fixed/sticky 悬浮层，避免截图被导航栏/浮窗污染（`:372-503`）。
- 天然规避字体反爬。

**局限 / 坑**
- **无结构化数据**：这是与「题目信息获取」需求最致命的错配。要变成接口层，等于要重写成「DOM 取文本 + 字体解密」，本项目一行都用不上。
- **含写操作**：`try_click_all_choice_divs` 会点击所有选项（`:355-370`）。若在未提交的作业页运行，可能改动作答状态。用于只读场景必须先注释掉该调用（`:404`）。
- 无 License，法律状态不明；无测试；单文件 1,106 行，函数间靠全局变量（`BASE_OUTPUT_DIR`、`SESSION_FILE`）耦合。
- 强依赖本机 Chrome + chromedriver + 图形环境（首次登录需有头浏览器），不适合服务器/容器化。
- 选择器硬编码（`iframe#frame_content-zy`、`div.bottomList ul li[onclick*='goTask']`），学习通改版即失效，且无诊断日志帮助定位（只有 `DEBUG_HTML=False` 开关）。
- 只支持「作业」，不支持考试/章节测验；`is_work_list_url` 只认 `mooc2/work/list`（`:152-160`）。

## 结论

**「题目留档/打印」工具，不是「题目信息获取接口层」。** 它能把作业题目可靠地变成可读的图片和 PDF，并顺带绕过了字体反爬，但完全不产出结构化字段，且为了截图会点击页面上的所有选项（属于写操作）。若需求是「只读地拿到题目内容」用于后续处理，本项目只能作为「CDP 长图 + 按题切图」的工程参考，解析与取数应改用 `chenhuilin2/chaoxing-work-export`。
