# hazuki-keatsu/xuexitong-ppt-downloader

| 项 | 内容 |
|---|---|
| 仓库地址 | https://github.com/hazuki-keatsu/xuexitong-ppt-downloader |
| Star | 29（2026-10 抓取） |
| 主语言 | TypeScript（Tampermonkey 用户脚本 + 浏览器扩展） |
| License | MIT |
| 最近提交 | 2026-06-07 |
| 项目类型 | 浏览器端资源提取（只读） |
| 与「信息获取」需求契合度 | ★★★☆☆ |
| 代码规模 | `src/` 约 15 个 TS 文件；仓库 35MB（含 `dist/`、`assets/` 构建产物与图片） |

## 一句话定位

当老师**禁止下载**课件时，绕过"下载按钮不可用"，直接走**在线预览 iframe**，把每一页幻灯片图片抓下来，在前端合成 PDF。全程只读，不碰任何写接口。

## 覆盖的信息域

| 业务域 | 支持 | 实现方式 | 备注 |
|---|---|---|---|
| 课程列表 | ❌ | — | 依赖用户已打开的课程页 |
| 章节与任务点 | ⚪ | 监听章节 iframe | 只提取 PPT，不枚举章节 |
| 作业列表/详情 | ❌ | — | |
| 考试安排 | ❌ | — | |
| 通知 | ❌ | — | |
| 课程资料 | ✅ | 资料区 iframe 内的 `panView` | **核心能力** |
| 课表 | ❌ | — | |
| 云盘 | ⚪ | 走 `panView` 预览 | 间接 |
| 消息/IM | ❌ | — | |

## 关键接口（从代码提取）

| 用途 | 方法 | URL / 路径 | 关键参数 | 出处 |
|---|---|---|---|---|
| 提取课件元信息 | — | iframe `data` 属性（JSON，含 `name`） | — | `src/core/ppt-extractor.ts:15-29` |
| 定位预览容器 | — | iframe 内 `#panView`（二级 iframe） | — | `src/core/ppt-extractor.ts:43-47` |
| 枚举幻灯片 | — | `panViewDoc.querySelectorAll('li[id^="anchor"]')` | — | `src/core/ppt-extractor.ts:56-64` |
| 推导图片基址 | — | 取首图 `src`，正则去掉 `/\d+\.png$` 得 baseUrl | — | `src/core/ppt-extractor.ts:71-73` |
| 章节课件 | — | `chapter-downloader.ts` | — | `src/core/downloaders/chapter-downloader.ts` |
| 资料区课件 | — | `material-downloader.ts` | — | `src/core/downloaders/material-downloader.ts` |

> 关键洞察：**幻灯片是以 `{baseUrl}/{页码}.png` 的形式直接可访问的**。所谓"禁止下载"只是隐藏了下载按钮，预览图片本身没有鉴权。这是本项目最值得记下的一点。

## 登录与会话

- 登录方式：**不需要**——脚本运行在已登录的浏览器页面里，复用页面 Cookie
- 会话持久化：浏览器
- 关键文件：`src/index.ts`、`src/core/downloaders/*`

## 架构与工程质量

- 目录结构清晰：`core/`（提取器、下载器、PDF 生成）、`ui/`（按钮、进度）、`utils/`（图片下载、iframe 助手）、`extension/`（浏览器扩展适配）
- 依赖：TypeScript、Web Worker（`pdf-worker.ts` 做并发 PDF 合成）
- 配置化：`src/config.ts` 有 `MAX_PAGES_PER_PDF=500`（自动分卷）、`BATCH_SIZE=15`（并发）、`IMAGE_QUALITY`
- 测试：无
- 文档质量：README 详尽（安装两种方式、FAQ、分卷说明），有免责声明

## 可复用性评估

**优点**
- 解决了一个真实痛点，且**只读**——不违反本调研的边界
- 工程细节到位：Web Worker 并发、自动分卷（>500 页）、PNG→JPEG 压缩（省 5~30%）、按原始尺寸布局
- 同时支持 Tampermonkey 与 Chrome/Edge 扩展
- MIT 许可，可放心参考

**局限 / 坑**
- **纯前端方案**：不能脱离浏览器批量跑，不适合做服务端采集
- 强依赖 iframe 的 DOM 结构（`#panView`、`li[id^="anchor"]`），学习通一改版就失效
- 只处理"图片型 PPT"（预览是逐页 PNG），对真 PDF/Word 无效
- 不产出结构化数据，只产出 PDF
- 仓库 35MB，`dist/` 是构建产物，读代码时忽略

## 结论

**不是信息获取接口层，但是"课程资料获取"的一个有效补充。**

如果你需要的是**课件的结构化内容**（文字、页码、标题），本项目帮不上；如果你需要的是**把禁止下载的课件拿下来**，它是现有项目里做得最完整的。

服务端场景建议改用 `DanMo661/Xuexitong-mcp` 的 `list_materials` + `download_material`（走 `downloadData` 302 签名链路，能下真正可下载的文件）；本项目的价值在于**覆盖那些 `downloadData` 拿不到、只能预览的课件**。
