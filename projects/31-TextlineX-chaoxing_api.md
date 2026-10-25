# TextlineX/chaoxing_api

| 项 | 内容 |
|---|---|
| 仓库地址 | https://github.com/TextlineX/chaoxing_api |
| Star | 0（2026-10 抓取） |
| 主语言 | JavaScript（Node + Express） |
| License | 未声明 |
| 最近提交 | 2025-11-10 |
| 项目类型 | 服务端封装（**小组网盘** REST API） |
| 与「信息获取」需求契合度 | ★☆☆☆☆ |
| 代码规模 | `src/` 约 20 个 JS 文件 + `docs/` 4 篇 API 文档 |

## 一句话定位

把**学习通小组网盘**（`groupweb` + `pan-yz` + `noteyd`）封装成一套带 JWT 认证的 RESTful API，主要给 Flutter 客户端用。声称是"超星网盘 API 服务"，实际是**课程小组的共享网盘**，不是个人云盘。

## 覆盖的信息域

| 业务域 | 支持 | 实现方式 | 备注 |
|---|---|---|---|
| 课程列表 | ❌ | — | 需要调用方自己提供 `bbsid`（小组 ID） |
| 章节与任务点 | ❌ | — | |
| 作业列表/详情 | ❌ | — | |
| 考试安排 | ❌ | — | |
| 通知 | ❌ | — | |
| 课程资料 | ❌ | — | |
| 课表 | ❌ | — | |
| 小组网盘 | ✅ | `groupweb`/`pan-yz`/`noteyd` | 上传/下载/列表/建文件夹/移动 |
| 消息/IM | ❌ | — | |

## 关键接口（从代码提取）

| 用途 | 方法 | URL / 路径 | 关键参数 | 出处 |
|---|---|---|---|---|
| 小组网盘基址 | — | `https://groupweb.chaoxing.com` | — | `src/config/index.js:9` |
| 下载基址 | — | `https://noteyd.chaoxing.com` | — | `src/config/index.js:10` |
| 上传基址 | — | `https://pan-yz.chaoxing.com` | — | `src/config/index.js:11` |
| 文件状态轮询 | GET | `https://noteyd.chaoxing.com/screen/note_note/files/status/{fileId}` | `Referer: https://chaoxing.com/` | `src/api/chaoxing-presigned.js:77-83` |
| 上传 | POST | `https://pan-yz.chaoxing.com/upload` | multipart | `src/services/file.js:277`、`:393` |
| 文件列表 | — | 两次请求合并（folder + file） | `cookie`、`bbsid`、`folderId=-1` | `src/services/file.js:22-50` |
| 下载（签名 URL） | — | 取 `response.download` 拼 `expires` | — | `src/services/file.js:105-116` |

对外暴露的 REST 端点（`docs/api/flutter.md`）：

| 用途 | 方法 | 路径 |
|---|---|---|
| 注册 | POST | `/auth/register` |
| 登录 | POST | `/auth/login` |
| 文件列表 | GET | `/flutter/...` |
| 上传 | POST | `/flutter/...` |
| 下载 | GET | `/flutter/...` |
| 移动文件 | — | `src/api/mobile-move.js` |

## 登录与会话

- 登录方式：**不自己登录**。要求用户在注册时提供**超星 cookie**（`cookie` 字段），服务端存起来复用
- 会话持久化：数据库（NeDB/SQLite/MySQL/PostgreSQL/MongoDB 可选）+ JWT
- 关键文件：`src/services/auth.js`、`src/middleware/auth.js`

## 架构与工程质量

- 目录结构：分层清晰（`api/` / `services/` / `middleware/` / `config/`），有 Vercel Serverless 适配（`src/api/index-vercel.js`）
- 依赖：Express、Axios、Multer、Bcrypt、JWT、多种数据库驱动
- 测试：无
- 文档质量：`docs/api/` 下有中英双语 API 文档（`flutter.md` / `flutter.cn.md` / `auth.md` / `auth.cn.md`），这在同类项目里算好的

## 可复用性评估

**优点**
- 小组网盘的**下载签名链路**（`noteyd` 的 `files/status` + `expires` 拼接）在别的项目里很少见，有一定参考价值
- 中英双语文档，工程结构规范
- Serverless 适配，可直接部署到 Vercel

**局限 / 坑**
- **不是信息获取项目**：它只做网盘存取，与课程/作业/考试/通知无关
- 设计上要求用户**把超星 cookie 交给服务端**并长期存储——不适合自用以外场景
- 需要调用方自己知道 `bbsid`（小组 ID），没有自动发现能力
- 无 License
- 支持 5 种数据库的"过度设计"，反而增加了部署复杂度

## 结论

**不推荐纳入信息获取方案。** 唯一值得记下的是 `noteyd.chaoxing.com/screen/note_note/files/status/{fileId}` 这个下载签名接口——如果将来需要下载小组共享的课件，这是现有项目里唯一提到它的。

个人云盘读取请用 `DanMo661/Xuexitong-mcp` 的 `list_pan_files`；课程资料下载请用它的 `download_material`。
