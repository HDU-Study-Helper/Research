# Chris-lab565/xuexitong-api

| 项 | 内容 |
|---|---|
| 仓库地址 | https://github.com/Chris-lab565/xuexitong-api |
| Star | 0（2026-10 抓取） |
| 主语言 | JavaScript（Vercel Serverless） |
| License | 未声明 |
| 最近提交 | 2026-04-22 |
| 项目类型 | 薄封装（2 个端点） |
| 与「信息获取」需求契合度 | ★☆☆☆☆ |
| 代码规模 | 单文件 `api/index.js`，99 行 |

## 一句话定位

一个 Vercel Serverless 函数，只做两件事：用用户传来的 `JSESSIONID` 调 `getAllWork` 拿作业，以及转调 OpenAI 做"AI 答题"。**第二个端点属于本调研明确排除的类型。**

## 覆盖的信息域

| 业务域 | 支持 | 实现方式 | 备注 |
|---|---|---|---|
| 课程列表 | ❌ | — | |
| 章节与任务点 | ❌ | — | |
| 作业列表 | ✅（薄） | `mooc1-api.chaoxing.com/mooc-ans/work/getAllWork` | 直接把响应体转发 |
| 作业详情 | ❌ | — | |
| 考试安排 | ❌ | — | |
| 通知 | ❌ | — | |
| 课程资料 | ❌ | — | |
| 课表 | ❌ | — | |
| 云盘 | ❌ | — | |
| AI 答题 | ⚠️ | 转调 `api.openai.com` | **L3 类，本调研排除** |

## 关键接口（从代码提取）

| 用途 | 方法 | URL | 关键参数 | 出处 |
|---|---|---|---|---|
| 健康检查 | GET | `/api/health` | — | `api/index.js:26` |
| 作业列表 | GET | 服务端转调 `https://mooc1-api.chaoxing.com/mooc-ans/work/getAllWork` | Header `Cookie: JSESSIONID={sessionId}`（来自 `x-session-id`） | `api/index.js:43-46` |
| AI 答题 | POST | `/api/ai/answer` → `https://api.openai.com/v1/chat/completions` | — | `api/index.js:61-71` |

## 登录与会话

- 登录方式：**不做登录**，要求调用方自己从浏览器抠 `JSESSIONID` 传进来
- 会话持久化：无
- 关键文件：`api/index.js`

## 架构与工程质量

- 目录结构：`api/index.js` + `package.json` + `vercel.json`
- 依赖：`axios`
- 测试：无
- 文档质量：无 README

## 可复用性评估

**优点**
- 极短（99 行），可 5 分钟读完，适合了解"最小可行封装"长什么样
- 用了 `getAllWork` 这个 APP 端接口——该接口在其它项目里出现频率低（只有它和 `yatori-go-core`），可作交叉印证
- CORS 处理完整

**局限 / 坑**
- **只有 1 个信息获取端点**，且只是转发，不做任何解析
- 要求用户手动提供 `JSESSIONID`，且直接拼进 `Cookie` 头——没有登录流程
- 包含 `/api/ai/answer`（AI 答题），属于本调研明确排除的"代做"类
- 无 License、无文档、无测试、0 星
- `getAllWork` 不带 `courseId`/`classId` 是否可用存疑，代码里也没传

## 结论

**不推荐。** 唯一价值是印证了 `mooc-ans/work/getAllWork` 这个接口的存在。信息获取请用 A 类项目；`getAllWork` 的可用性建议用真实账号单独验证后再考虑。
