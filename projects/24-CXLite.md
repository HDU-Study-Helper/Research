# CXLite/CXLite

> ⚠️ 重要说明：主仓库本身**没有应用代码**。`application/` 是空的 git submodule（指向 `CXLite/CXLite_Server`），UI 是 `setup.sh` 从 `termnal_web` 的 release 下载的 `static.zip`。本卡片的分析对象是**拉取子模块后的真实后端** `CXLite_Server`。

| 项 | 内容 |
|---|---|
| 仓库地址 | https://github.com/CXLite/CXLite（后端：https://github.com/CXLite/CXLite_Server） |
| Star | 7（2026-10 抓取） |
| 主语言 | Shell + Python（Kivy/buildozer 打包 Android） |
| License | 未声明 |
| 最近提交 | 2024-12-20 |
| 项目类型 | **刷课自动化**（含写操作） |
| 与「信息获取」需求契合度 | ★☆☆☆☆（**作为协议参考**才有价值） |
| 代码规模 | 主仓库仅构建脚本（8 个 `.sh`，`application/` 0 文件）；`CXLite_Server` 约 1,304 行 Python（`api/base.py` 为主） |

## 一句话定位

用 Kivy + buildozer 把"超星刷课脚本"打包成 Android APP，后端 Python 提供接口、前端 WebView 展示本地网页。**其主体是自动完成视频/文档/作业任务点**，属于本调研明确排除的类型；只有 `api/base.py` 里的只读方法值得当作协议参考。

## 覆盖的信息域

| 业务域 | 支持 | 实现方式（接口/页面解析） | 备注 |
|---|---|---|---|
| 课程列表 | ✅ | `mooc2-ans/visit/courselistdata` 页面解析 | 只读，可用 |
| 章节与任务点 | ✅ | `mooc2-ans/mycourse/studentcourse` + `mooc-ans/knowledge/cards` | 只读，可用 |
| 作业列表/详情 | ⚠️ | `mooc-ans/api/work` | **随后会调用 `addStudentWorkNew` 提交** |
| 考试安排 | ❌ | — | 未实现 |
| 通知 | ❌ | — | 未实现 |
| 课程资料 | ⚪ | `ananas/job/document`、`ananas/job/readv2` | 只取任务点内容，不做资料区 |
| 课表 | ❌ | — | 未实现 |
| 云盘 | ❌ | — | 未实现 |
| 消息/IM | ❌ | — | 未实现 |
| **学习进度上报** | 🔴 | `mooc-ans/multimedia/log/a/`（`video_progress_log`） | **L2 写操作，刷课核心** |
| **作业提交** | 🔴 | `mooc-ans/work/addStudentWorkNew`、`work/doHomeWorkNew`、`workHandle/handle` | **L3 写操作** |

## 关键接口（从 `CXLite_Server` 代码提取）

| 用途 | 方法 | URL / 路径 | 关键参数 | 出处 |
|---|---|---|---|---|
| 登录 | POST | `https://passport2.chaoxing.com/fanyalogin` | AES(`username`/`password`) | `api/base.py:61-83`（`login`） |
| 取 fid | GET | `https://i.chaoxing.com/base` 解析 | — | `api/base.py:84-87` |
| 取 uid | GET | 同上 | — | `api/base.py:88-91` |
| **课程列表** | GET | `https://mooc2-ans.chaoxing.com/mooc2-ans/visit/courselistdata` | — | `api/base.py:92-137`（`get_course_list`） |
| **章节目录** | GET | `https://mooc2-ans.chaoxing.com/mooc2-ans/mycourse/studentcourse` | `courseid`、`clazzid`、`cpi` | `api/base.py:138-146`（`get_course_point`） |
| **任务点列表** | GET | `https://mooc1.chaoxing.com/mooc-ans/knowledge/cards` | `clazzid`、`courseid`、`knowledgeid`、`num` | `api/base.py:147-167`（`get_job_list`） |
| 视频参数 | GET | `https://mooc1.chaoxing.com/ananas/status/{jobid}` | `k`、`flag` | 代码内散见 |
| 文档任务 | GET | `https://mooc1.chaoxing.com/ananas/job/document` | `jobid`、`knowledgeid`、`courseid`、`clazzid`、`ut=s` | 同上 |
| 阅读任务 | GET | `https://mooc1.chaoxing.com/ananas/job/readv2` | 同上 | 同上 |
| 视频播放页 | GET | `https://mooc1.chaoxing.com/ananas/modules/video/index.html` | `?v=2023-1110-1610` | 同上 |
| 音频播放页 | GET | `https://mooc1.chaoxing.com/ananas/modules/audio/index_new.html` | `?v=2023-0428-1705` | 同上 |
| 🔴 视频进度上报 | GET | `https://mooc1.chaoxing.com/mooc-ans/multimedia/log/a/` | `clazzId`、`jobid`、`objectId`、`playingTime`、`duration`、`userid`、`enc` | `api/base.py:168-209`（`get_enc` + `video_progress_log`） |
| 🔴 作业作答页 | GET | `https://mooc1.chaoxing.com/mooc-ans/api/work` | `workId`、`courseId`、`classId`、`enc` | `api/base.py:248`（`study_work`） |
| 🔴 提交作业 | POST | `https://mooc1.chaoxing.com/mooc-ans/work/addStudentWorkNew` | 答案表单 | 同上 |
| 🔴 提交作业（旧） | POST | `https://mooc1.chaoxing.com/mooc-ans/work/doHomeWorkNew` | — | 同上 |
| 🔴 任务处理 | POST | `https://mooc1.chaoxing.com/mooc-ans/workHandle/handle` | — | 同上 |

### 值得注意的两处实现细节

1. **`get_enc`（`api/base.py:168-172`）——视频进度上报的签名生成**
   视频上报需要 `enc`，由 `clazzId`/`jobid`/`objectId`/`playingTime`/`duration`/`userid` 组合算出。**这是刷课的关键**，也是"只读场景完全用不到"的部分。

2. **字体解密**：`api/cxsecret_font.py` + `api/font_decoder.py` + `api/decode.py`
   作业/测验题目有字体反爬，本项目带了解密实现。这部分**对"题目信息获取"是可复用的**（与 `chenhuilin2/chaoxing-work-export` 的 `cxsecret-font.ts` 是同一类方案，可交叉验证）。

## 登录与会话

- 登录方式：账号密码（网页端 `fanyalogin`，AES）
- AES：与生态内其它项目一致的固定 key/iv
- 会话持久化：`requests.Session` + `api/cookies.py` 管理 Cookie
- 关键文件：`api/base.py`（`Account` / `Chaoxing` 两个类）、`api/cookies.py`

## 架构与工程质量

- 主仓库：`buildozer.spec` + `build-android/*.sh`（8 个脚本：构建、adb 安装、清理、签名、push、logcat）+ `setup.sh`（拉子模块 + 下载 UI zip）
- 后端：`app.py`（Flask + Celery）、`main_callfunc.py`（186 行 CLI 主流程）、`api/{base,answer,cipher,cookies,config,decode,cxsecret_font,font_decoder,process,exceptions,logger}.py`
- 一个有趣的设计：`main_callfunc.py:66-186` 用 `RollBackManager` 支持"课程任务回滚"，下标遍历任务点
- 依赖：Flask、Celery、requests、Kivy、buildozer
- 测试：无（`test.py` 是空壳）
- 文档质量：README 只有 3 行构建命令

## 可复用性评估

**优点**
- `api/base.py` 的 `Chaoxing` 类是一份**结构清晰的协议清单**（登录→课程→章节→任务点→各类型任务），类方法命名直白
- 字体解密实现完整（`cxsecret_font.py`/`font_decoder.py`），对抓题目有参考价值
- 唯一一个演示"如何把超星协议封装成手机 APP"的项目（buildozer + WebView + 本地后端）

**局限 / 坑**
- 🔴 **主体是刷课**。`study_video` / `study_document` / `study_work` / `strdy_read`（原文拼写错误）全部是写操作：上报视频进度、自动提交作业
- 主仓库**没有源码**，`application/` 是空 submodule——不跑 `git submodule update --init` 的话，clone 下来什么也看不到（这是一个真实的坑）
- UI 依赖 `setup.sh` 从 GitHub release 下载 zip，链接已指向 `termnal_web`（项目改名过），可能失效
- 无 License，2024 年后未更新
- 脚本里残留真实 ID：`doHomeWorkNew?courseId=246831735`（作者调试留下的硬编码）
- `study_work` 内置"随机答案"逻辑（`random_answer`，`api/base.py:251`），性质是蒙答案而非获取答案

## 结论

**不作为方案，仅作协议参考。**

- **可直接复用的是只读那一段**：`get_course_list`（`base.py:92`）、`get_course_point`（`:138`）、`get_job_list`（`:147`），以及字体解密（`cxsecret_font.py`）。
- **必须避开**：`video_progress_log`、`study_video`、`study_document`、`study_work`、`strdy_read`——这些是 L2/L3 写操作。
- 检查仓库时**务必先 `git submodule update --init --recursive`**，否则会误判为"空项目"。

信息获取请用 A 类项目（`DanMo661/Xuexitong-mcp`、`DeliciousBuding/chaoxing`）；字体解密可交叉参考本项目与 `chenhuilin2/chaoxing-work-export`。
