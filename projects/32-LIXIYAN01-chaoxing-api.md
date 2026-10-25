# LIXIYAN01/chaoxing-api

| 项 | 内容 |
|---|---|
| 仓库地址 | https://github.com/LIXIYAN01/chaoxing-api |
| Star | 2（2026-10 抓取） |
| 主语言 | Python |
| License | 未声明 |
| 最近提交 | 2026-06-26 |
| 项目类型 | **文档 + 研究工具**（API 参考手册 + 抓取脚本） |
| 与「信息获取」需求契合度 | ★★★★★（**文档价值**，非代码价值） |
| 代码规模 | `API_REFERENCE.md` 705 行；`chaoxing_check.py`、`chaoxing_extract.py`、`chaoxing_final.py`、`examples/` |

## 一句话定位

**全网最完整的中文学习通接口文档**。`API_REFERENCE.md` 用 705 行把登录、课程、作业、考试、统计、讨论、用户、`enc` 机制、隐藏字段清单、DOM 结构全部写清楚了，且区分了每个接口的**实测状态**。

> 这是本调研中**性价比最高的单个文件**。2 星，但比 3000 星的刷课脚本有用得多。

## 覆盖的信息域

| 业务域 | 支持 | 实现方式（接口/页面解析） | 备注 |
|---|---|---|---|
| 课程列表 | ✅ | `mooc2-ans/visit/courses/list` 页面解析 | 有完整正则示例 |
| 课程中间页 | ✅ | `mooc1/visit/stucoursemiddle` | **完整隐藏字段表** |
| 章节与任务点 | ⚠️ | 只记录路径，标注"JS 动态构造，待分析" | |
| 作业列表 | ✅ | `mooc1/mooc2/work/list` | 含 `<li data aria-label>` 解析 |
| 作业详情 | ✅ | `mooc1/mooc-ans/mooc2/work/task` | **含完整 DOM 结构与 Python 解析函数** |
| 作业答题记录 | ✅ | `mooc-ans/mooc2/work/answer-list` | |
| 考试安排 | ⚠️ | `exam-ans/mooc2/exam/exam-list` | 作者标注"详情解析待逆向" |
| 通知 | ⚪ | 仅列出域名，标注"未验证" | |
| 课程资料 | ⚪ | 仅列出相对路径 | |
| 课表 | ❌ | — | 未涉及 |
| 云盘 | ❌ | — | 未涉及 |
| 成绩统计 | ✅ | `stat2-ans/stat2/overall-score/stu-score` | |
| 讨论 | ✅ | `groupweb/course/topic/topicList` | |
| 用户信息 | ✅ | `passport2/mooc/account`、`i.chaoxing.com/base` | |

## 关键接口（从 `API_REFERENCE.md` 提取）

| 用途 | 方法 | URL | 关键参数 | 出处（章节） |
|---|---|---|---|---|
| 登录 | POST | `http://passport2.chaoxing.com/fanyalogin` | `fid=-1`、`uname`/`password`=AES、`refer`、`t=true`、`forbidotherlogin=0` | §2.1 |
| 课程列表 | GET | `http://mooc2-ans.chaoxing.com/visit/courses/list` | `v`={ms}、`rss=1`、`start`、`size=500` | §3.1 |
| 课程主页 | GET | `http://mooc1.chaoxing.com/visit/stucoursemiddle` | `courseid`、`clazzid` | §3.2 |
| 作业列表 | GET | `http://mooc1.chaoxing.com/mooc2/work/list` | `courseId`、`classId`、`enc=workEnc`；需 `X-Requested-With` | §4.1 |
| 作业详情 | GET | `http://mooc1.chaoxing.com/mooc-ans/mooc2/work/task` | `courseId`、`classId`、`cpi`、`workId`、`answerId`、`enc` | §4.2 |
| 答题记录 | GET | `http://mooc1.chaoxing.com/mooc-ans/mooc2/work/answer-list` | 同上 | §4.3 |
| 考试列表 | GET | `http://mooc1.chaoxing.com/exam-ans/mooc2/exam/exam-list` | `courseId`、`classId`、`enc=examEnc` | §5.1 |
| 综合成绩 | GET | `http://stat2-ans.chaoxing.com/stat2/overall-score/stu-score` | `courseid`、`clazzid`、`cpi`、`ut=s` | §6.1 |
| 学习数据 | GET | `http://stat2-ans.chaoxing.com/study-data/index` | `courseId`、`classId`、`cpi` | §6.2（**403**） |
| 知识点图谱 | GET | `http://stat2-ans.chaoxing.com/study-knowledge/index` | 同上 | §6.3（**403**） |
| 讨论列表 | GET | `http://groupweb.chaoxing.com/course/topic/topicList` | `courseId`、`clazzid`、`bbsid`、`cpi`、`enc` | §7 |
| 用户信息 | GET | `http://passport2.chaoxing.com/mooc/account` | — | §8.1 |
| 课堂活动 | GET | `http://mobilelearn.chaoxing.com/page/active/stuActiveList` | `courseId`、`classId`、`fid` | §8.3 |

## 登录与会话

- 登录方式：账号密码
- AES：`AES-128-CBC`，`key == iv == "u2oh6Vu^HWe4_AES"`，PKCS7，base64
- 会话持久化：`requests.Session` + 可选 Cookie 缓存（`ChaoxingSession.login(force=False)`）
- 成功判定：`resp.json()["status"] == True` 且 Cookie 中出现 `_uid`
- 关键文件：`API_REFERENCE.md` §2、`chaoxing_check.py`

## 架构与工程质量

- `API_REFERENCE.md`：10 大章、带目录锚点、参数表、Python 示例、DOM 结构图、域名表、`enc` 详解、隐藏字段 JSON 清单
- `chaoxing_check.py`：端到端脚本（登录→课程→作业详情）
- `research_tools.py`：`ChaoxingSession` 会话管理器 + `extract_hidden_inputs` / `extract_data_urls` / `analyze_response` 等分析工具
- `examples/`、`SKILL.md`：给 AI Agent 用的技能描述
- 测试：无自动化测试，但文档里逐条标注了实测结果（含 403 这类失败）

## 可复用性评估

**优点**
- **文档质量断层第一**。本调研 30+ 个项目里，没有任何一个把接口讲得这么清楚
- 明确标注了"哪些可用、哪些 403、哪些待逆向"——比只写成功案例的文档诚实得多
- `enc` 家族的解释（§10.2）是全生态最清楚的
- 隐藏字段清单（§10.3，20 个字段的 JSON）可直接当解析目标
- `research_tools.py` 的分析函数设计得很好，适合做二次逆向

**局限 / 坑**
- **代码是"研究脚本"而非产品**：`chaoxing_check.py` 硬编码了个人课程 ID，`chaoxing_final.py` 命名说明是反复试错产物
- 通知、资料、课表三块**没有覆盖**（通知只标注"未验证"）
- 章节任务点没做，只列了路径
- 只有 2 星，作者不一定会长期维护
- 无 License
- 部分 URL 用 `http://`（非 https），实际应走 https

## 结论

**必读，但不是运行依赖。** 建议：

1. **开工前先通读 `API_REFERENCE.md`**——能省掉大量试错
2. 代码不要直接用（硬编码 + 实验性质），用 `DanMo661/Xuexitong-mcp` 或 `DeliciousBuding/chaoxing` 当实现
3. 它缺失的通知/资料/课表，正好由 `Xuexitong-mcp` 补齐——两者**互补性极强**

本调研的 `02-接口清单.md` 在整理时大量引用了这份文档，并做了交叉验证。
