# 教学平台信息获取接口研究目录

## 钉钉 Workspace CLI（新增，2026-10-20）

目标不是教学平台，而是钉钉官方开源 Go CLI（`dws`）的源码分析与「集成进自定义应用、脱离官方二进制」可行性评估，单独成册。

- [研究目录](dingtalk-cli/README.md)、[主报告](dingtalk-cli/dingtalk-cli-integration-feasibility.md)。
- 结论：技术可行（无二进制验签、协议公开、官方预留 overlay 钩子），但依赖转移到服务端——组织 CLI 准入（`/cli/cliAuthEnabled`）、MCP 网关是否接受自有应用 token、以及 `runtimepayload`/SafeChat/AEM 三个非 Apache-2.0 组件。
- 已实测：自编译 53s / 50MB、启动 0.35s、冷 Schema 9.8s（缓存 21MB）、32 产品 1501 工具；未做登录态实测，自有应用 token 的网关接受度仍需约 1 小时 PoC 验证。

## 杭电 SSO 与正方教务（新增）

- [研究目录](hdu-sso/README.md)、[账密登录与 CAS 教务接入报告](hdu-sso/REPORT.md)。
- SSO 与教务接入已跑通：保留官方 service，把已观察到的教务跳转升级为 HTTPS，菜单和课表均验证成功。2026–2027 第一学期返回 17 条课表安排、3 条实践记录；仅验证课表端点，未运行完整 SDK 解析。详见 [课表验证](hdu-sso/TIMETABLE_CHECK.md)。


## 中国大学 MOOC（本轮新增，2026-10-25）

目标平台为 `icourse163.org`，与下方超星学习通资料分开管理。

- [中国大学 MOOC 调研报告](mooc/REPORT.md)：候选排序、课程/作业/考试/通知覆盖、接口线索与限制。
- [检索来源记录](mooc/SEARCH_LOG.md)、[项目对照 CSV](mooc/projects.csv)、[源码与提交清单](mooc/REPOSITORIES.md)。
- [源码核实笔记](mooc/notes/) 与 [本轮新增克隆](mooc/repos/)。

本轮仅做公开源码静态核实，没有登录账号或验收在线业务接口。下面保留的超星报告属于既有材料，其中历史实测、星标、统计和推荐结论不是本轮对中国大学 MOOC 的验证。

---

# 既有资料：学习通（超星）信息获取接口 —— 逆向项目调研

> 调研目标：在 GitHub 等平台寻找**可用于获取学习通课程 / 作业 / 考试 / 通知内容**的接口逆向项目。
> 明确排除刷课、代考、代签类项目（仅作为协议参考保留，且标注为不可运行）。
>
> 调研时间：2026-10-19 ｜ 克隆仓库：34 个目录 / 33 个项目 ｜ 扫描出 582 处接口引用、234 个唯一 endpoint

---

## 结论先行

1. **真正做"只读信息获取"的项目很少，且 Star 极低（0~10）。** 高星项目（3000+★）几乎全是刷课/签到脚本。不要按 Star 找答案。
2. **2026 年最可靠的两个项目是**：
   - [`DanMo661/Xuexitong-mcp`](https://github.com/DanMo661/Xuexitong-mcp) —— 16 个只读工具，覆盖课表/课程/资料/作业/考试/章节进度/通知/云盘，作者声明全部经真实账号实测。
   - [`DeliciousBuding/chaoxing`](https://github.com/DeliciousBuding/chaoxing) —— Go 实现，13 个只读 operation，工程化程度最高（OAuth、覆盖率元数据、CI 测试），明确声明永不提交/答题/签到。
3. **最好的接口文档**不在高星项目里，而在 2★ 的 [`LIXIYAN01/chaoxing-api`](https://github.com/LIXIYAN01/chaoxing-api) 的 `API_REFERENCE.md`（705 行，含完整参数表、DOM 结构、`enc` 机制详解）。
4. **技术难点只有一个：`enc` 签名家族**（`enc`/`workEnc`/`examEnc`/`openc`/`oldenc`），按课程、按模块、随会话刷新，不能缓存复用。所有项目都在这一点上踩过坑。
5. **平台极少返回 JSON**，除课表、通知、云盘、课程列表（`backclazzdata`）、移动端 `v2/apis` 外，其余都是服务端渲染 HTML，必须解析。但有一条更干净的路：**移动端 `gas/clazz` + `gas/knowledge`** 能用 JSON 拿章节树和任务点进度（`fields=` 字段选择），建议作为 HTML 解析的 fallback。
6. **两个业务域的覆盖度远低于预期**：
   - **通知**：33 个项目中只有 3 个实现了（Xuexitong-mcp / DeliciousBuding / xuexitong-skill）。**6 个"作业提醒"类项目全部不做通知。**
   - **消息/IM**：只有 1 个（ChaoXingMessageMCP），且依赖 Playwright + 真实浏览器。
   → 详见 [`01-项目总览.md`](01-项目总览.md) 的「覆盖度交叉验证」。
7. **这些接口是真能跑通的（已实测）。** 用真实账号二维码登录后，课程列表 / 作业列表 / 章节任务点 / 通知 / 考试安排 / 课程资料 / 个人资料 **8 个核心接口全部返回了预期数据**；同时抓出 2 处此前靠「项目互相印证」得不出的错误（课表数组键名、资料页解析目标）。
   - 另有 2 个接口未跑通：课程内考试列表返回「参数传递不正确！」，讨论话题缺 `bbsid` 时返回「提示」页。
   - **重要：失败时 HTTP 仍是 200**，页面内容才是判断依据。见 [`05-实测验证.md`](05-实测验证.md)。

---

## 文档索引

| 文件 | 内容 |
|---|---|
| [`01-项目总览.md`](01-项目总览.md) | 33 个项目分类总表（A 只读 / B 提醒 / C 题目 / D 协议库 / E 周边 / F 文档），含契合度评分 |
| [`02-接口清单.md`](02-接口清单.md) | **核心**：按业务域整理的 234 个接口，含方法/URL/参数/出处/验证状态 |
| [`03-工程实施指南.md`](03-工程实施指南.md) | 怎么搭一层信息获取接口：架构分层、`enc` 机制、各业务域实现要点、反爬对策、复用决策表 |
| [`04-合规与风险.md`](04-合规与风险.md) | 读/写边界（L0~L4 分级）、法律与平台规则、各项目风险等级 |
| [`05-实测验证.md`](05-实测验证.md) | **真实账号实测报告**：11 个接口的验证结论 + 2 处文档修正 |
| [`projects/`](projects/) | 每个项目的详细分析卡片 |
| [`raw/endpoint_matrix.md`](raw/endpoint_matrix.md) | 原始接口矩阵：234 个 endpoint × 引用项目 |
| [`raw/github_search/`](raw/github_search/) | 原始 GitHub 搜索 JSON 结果（可复现） |
| [`live/`](live/) | 实测脚本（`qr_login.py` 扫码登录、`probe_readonly.py` 只读探测）与原始响应 |
| [`repos/`](repos/) | 克隆的 34 个仓库源码（`--depth 1`） |
| [`clone_list.txt`](clone_list.txt) | 克隆清单 |

---

## 按需求速查

**我要「把作业列出来 + 看截止时间」**
→ `DanMo661/Xuexitong-mcp` 的 `list_homework` / `get_homework_deadlines`
→ 接口：`GET mooc1.chaoxing.com/mooc-ans/mooc2/work/list`（需 `workEnc`+`stuenc`+`openc`）

**我要「考试安排」**
→ `list_exams`（全校）走 `GET mooc1-api.chaoxing.com/exam-ans/exam/test/examcode/examlist`
→ 单课程考试走 `GET mooc1.chaoxing.com/exam-ans/mooc2/exam/exam-list`（需 `examEnc`）

**我要「通知」**
→ `POST notice.chaoxing.com/pc/notice/getNoticeList`，`content` 字段就是全文，`lastValue`←`lastGetId` 翻页

**我要「课程 + 章节 + 任务点进度」**
→ `GET mooc2-ans.chaoxing.com/mooc2-ans/mycourse/studentcourse`（需中间页 `enc`+`openc`）

**我要「课表」**
→ `POST kb.chaoxing.com/pc/curriculum/getMyLessons`，逐周请求

**我要「课程资料下载」**
→ `GET mooc2-ans.../coursedata/stu-datalist` → `GET mooc1.chaoxing.com/coursedata/downloadData`（302→CDN，必须带 `Referer: https://pan-yz.chaoxing.com/`）

**我要「给 AI Agent 用」**
→ `DanMo661/Xuexitong-mcp` 或 `DeliciousBuding/chaoxing`，都是 MCP Server

**我要「自己实现」**
→ 先读 `02-接口清单.md`，再读 `LIXIYAN01/chaoxing-api/API_REFERENCE.md`，会话层直接抄 `Xuexitong-mcp/xuexitong_mcp/client.py`

---

## 一条必须划清的线

本调研只覆盖**只读（L0）**接口。文档中出现的写接口仅作为「识别并避开」的标注：

| 绝不能碰 | 后果 |
|---|---|
| `multimedia/log/a/`、`studentstudyAjax` | 伪造学习进度 → 刷课 |
| `work/addStudentWorkNew`、`work/doHomeWorkNew` | 提交作业 → 代做 |
| `exam/phone/start`、`exam/test/...Submit` | 参加/提交考试 → 代考 |
| `newsign/preSign`、`pptSign/stuSignajax` | 签到 → 代签 |

详见 [`04-合规与风险.md`](04-合规与风险.md)。

---

## 复现方式

```bash
cd research
# 搜索原始数据在 raw/github_search/*.json
# 重新拉取全部仓库：
cd repos && xargs -P 8 -I{} git clone --depth 1 https://github.com/{}.git < ../clone_list.txt
```

注意两个坑（都是本调研实际踩到的）：

1. **`DeliciousBuding/chaoxing` 与 `MoonShadowIllusion/chaoxing` 同名**，浅克隆到同一目录会互相覆盖。本调研把后者克隆为 `repos/chaoxing-app`。
2. **`CXLite/CXLite` 主仓库没有源码**，`application/` 是空 submodule，必须 `git submodule update --init` 或单独拉 `CXLite/CXLite_Server`（本调研已拉为 `repos/CXLite_Server`）。

---

## 可信度说明

- **所有接口均从源码提取**，不采信 README 的自我描述。每张卡片的关键接口表都带 `文件:行号` 出处。
- 全库共 **914 处 `文件:行号` 引用**经过自动校验（文件存在性 + 行号不越界），**0 处失效**。
- 验证状态五级：🟢 **本调研实测通过** / ✅ 作者声明实测 / 🟡 代码有实现但未声明实测 / ⚪ 仅提及或待逆向 / ❌ 失效。
- **已用真实账号（二维码登录）实测 11 个核心接口**：8 个完全通过、2 个需修正解析方式、1 个需补参数。实测纠正了 2 处此前只能靠项目互相印证的结论（课表键名 `lessonArray`、资料解析目标 `dataBody_td`）。详见 [`05-实测验证.md`](05-实测验证.md)。
- 实测全程只读：串行请求、间隔 1.5 秒、不翻页、不并发、不调用任何提交/上报/签到/进考场接口。
- 交叉验证：同一接口被多个独立项目实现时，会在 `02-接口清单.md` 的"出处"列并列列出，并在正文中说明差异（例如 `work/list` 的 `enc` 家族、`gas/knowledge` 的 `token` 常量）。
- 已剔除/降级的不实陈述举例：`xuexitong-skill` 的 README 声明"不提交"，但代码中存在 `upload-ans` 与 `doNormalHomeWorkSubmit` 写操作；`chaoxing-studyai-mcp` 名为 MCP Server，实际无任何工具实现。这类情况都在对应卡片中明确指出。
