# miloira/XueXiTong

| 项 | 内容 |
|---|---|
| 仓库地址 | https://github.com/miloira/XueXiTong |
| Star | 0（2026-10 抓取） |
| 主语言 | Python |
| License | MIT |
| 最近提交 | 2021-01-13 |
| 项目类型 | 协议逆向（个人脚本） |
| 与「信息获取」需求契合度 | ★★☆☆☆ |
| 代码规模 | 单文件 `XueXiTong.py`，约 130 行 |

## 一句话定位

README 只有一句 `The api of XueXiTong app.`——实际上逆向的是**网页端**接口（`fanyalogin` + Cookie），不是 APP 端。是作者自己用的一次性脚本，参数全部硬编码。

## 覆盖的信息域

| 业务域 | 支持 | 实现方式 | 备注 |
|---|---|---|---|
| 课程列表 | ❌ | — | 未实现 |
| 章节与任务点 | 部分 | `progressStatisticData` 页面 | 仅单门课进度 |
| 作业列表/详情 | ❌ | — | |
| 考试安排 | ❌ | — | |
| 通知 | ❌ | — | |
| 课程资料 | ❌ | — | |
| 课表 | ❌ | — | |
| 云盘 | ✅ | `pan-yz` 系列（列表/上传/下载/分享/容量） | **本项目最有价值的部分** |
| 消息/IM | ❌ | — | |

## 关键接口（从代码提取）

| 用途 | 方法 | URL | 关键参数 | 出处 |
|---|---|---|---|---|
| 登录 | POST | `http://passport2.chaoxing.com/fanyalogin` | `uname`/`password`（AES）、`refer` | `XueXiTong.py:29` |
| 单科学习进度 | GET | `https://mooc1-1.chaoxing.com/moocAnalysis/progressStatisticData` | `courseId`、`classId`、`userId`、`rank=0`、`pageSize=30`、`pageNum=1`、`ut=s`、`cpi`、`statisticSystem=0`、`openc` | `XueXiTong.py:37`（**参数硬编码**） |
| 章节访问埋点（写） | GET | `https://fystat-ans.chaoxing.com/log/setlog` | `personid`、`courseId`、`classId`、`encode`、`chapterId` | `XueXiTong.py:43`（**L1 写操作**） |
| 云盘文件目录 | GET | `http://pan-yz.chaoxing.com/opt/listres` | `puid=0`、`shareid=0`、`parentId`、`page=1`、`size=50`、`enc` | `XueXiTong.py:62` |
| 云盘分享 | POST | `http://pan-yz.chaoxing.com/share/create` | form_data | `XueXiTong.py:80` |
| 云盘容量 | GET | `http://pan-yz.chaoxing.com/opt/getLimitFlow` | `_={ts}` | `XueXiTong.py:87` |
| 云盘上传 | POST | `http://pan-yz.chaoxing.com/opt/upload` | multipart files | `XueXiTong.py:103` |
| 云盘下载 | GET | `http://pan-yz.chaoxing.com/download/downloadfile` | `fileid`、`puid` | `XueXiTong.py:121` |

## 登录与会话

- 登录方式：账号密码（网页端 `fanyalogin`）
- AES：`key = iv = u2oh6Vu^HWe4_AES`（与其它项目一致）
- 会话持久化：仅内存 Cookie
- 关键文件：`XueXiTong.py:20-35`

## 架构与工程质量

- 目录结构：单文件，无分层
- 依赖：`requests`、`pycryptodome`（推测）
- 测试：无
- 文档质量：**几乎没有**（README 只有一句话）

## 可复用性评估

**优点**
- 云盘接口覆盖较全（列表/上传/下载/分享/容量），是少数把云盘做完整的小项目
- 代码短，容易读懂

**局限 / 坑**
- **所有 ID 硬编码**：`courseId=203986614`、`classId=30498035`、`userId=68369903`、`openc=...`（`XueXiTong.py:37`），换账号完全不可用
- 没有课程列表、没有作业、没有考试、没有通知——**恰好缺了本调研最关心的四块**
- 2021 年的接口参数，`refer` 还是 `http%253A%252F%252Fi.chaoxing.com`（双重编码，现代接口已改为单层）
- 不含任何错误处理

## 结论

**不推荐作为方案基础**，只建议**把云盘那一段当参考**。云盘读取请优先用 `DanMo661/Xuexitong-mcp` 的 `list_pan_files`——它处理了每次会话变化的 `encstr`/`rootdir`/`currentPuid`，而本项目把这些也硬编码了。
