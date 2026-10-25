# kuizuo/chaoxing-sign

> 本卡片基于 `repos/chaoxing-sign` 的 `server/protocol/cx/index.ts`（566 行）、`server/api/cx/**`（16 个 handler）、`server/protocol/easemob/index.ts`、`constants/cx.ts` 实读。签到（写操作）是主体，但只读接口集中在协议类的前半段，已单独标出。

| 项 | 内容 |
|---|---|
| 仓库地址 | https://github.com/kuizuo/chaoxing-sign |
| Star | 209（2026-10 抓取） |
| 主语言 | TypeScript（Nuxt 3 + Nitro server routes + Prisma + PostgreSQL） |
| License | MIT（`Copyright (c) 2023-PRESENT Kuizuo`） |
| 最近提交 | 2024-11-25（`git log -1`） |
| 项目类型 | 签到协议复现的**完整 Web 应用**（前后端一体，含数据库、账号托管、自动监控） |
| 与「信息获取」需求契合度 | ★★★☆☆（只读接口只有 5 个，但「课程 + 活动流」这一层很干净） |
| 代码规模 | 105 个文件 / 47 个 `.ts` / `.ts`+`.vue` 合计 4908 行；协议核心 `server/protocol/cx/index.ts` 566 行 |

## 一句话定位

把「学习通签到」做成 SaaS 形态的 Nuxt 应用：**`server/protocol/cx` 是纯协议层**（`Cx` 类，一个账号一个实例），`server/api/cx/**` 是 REST 暴露层，Prisma 存账号/cookie/课程/签到历史，另用**环信 WebSocket 长连接监听签到消息**实现「秒签」。协议层的 `getCourseList()` / `getActivityList()` / `getActivityDetail()` / `getWebIM()` / `getPhotoFile()` 是本次调研可直接复用的只读部分。

## 覆盖的信息域

| 业务域 | 支持 | 实现方式（接口/页面解析） | 备注 |
|---|---|---|---|
| 课程列表 | ✅ | POST `http://mooc1-1.chaoxing.com/visit/courselistdata`，cheerio 解析 `.course`，从 `a[href]` 的 query 取 `courseid`/`clazzid`/`cpi` | `getCourseList()` L140-177；结果落库 `prisma.course`（`server/api/cx/courses/index.get.ts`） |
| 章节与任务点 | ❌ | 无 | 整个仓库无 `knowledge/cards` / `studentcourse` |
| 作业列表/详情 | ❌ | 无 | 仅把 `Homework = 19` 定义为活动类型，不拉作业内容 |
| 考试安排 | ❌ | 无 | — |
| 通知 | 部分 | `ActivityTypeEnum.Notice = 45` 已定义（`constants/cx.ts:11`），活动流 `activelist` 会返回该类型条目，但**无专门的通知接口/UI** | 可视为「活动流里混着通知」，不是真正的通知正文列表 |
| 课程资料 | 部分 | 仅云盘取图：`pan-yz.chaoxing.com/api/getMyDirAndFiles` 拿 `0.png`/`0.jpg` 用于拍照签到 | `getPhotoFile()` L555-559，**不是**课程资料接口 |
| 课表 | ❌ | 无 | — |
| 云盘 | 部分 | 同上，只读云盘根目录前 100 个文件（硬编码 `puid=42736002` + 固定 `_token`） | 硬编码 token，实际不可用于他人账号 |
| 消息/IM | ✅ | 环信（Easemob）WebSocket：`im-api-vip6-v2.easecdn.com/ws`，appKey `cx-dev#cxstudy`；先 `im.chaoxing.com/webim/me` 取 token | `server/protocol/easemob/index.ts:20-50`；用于监听签到消息，**技术上可用于接收任意 IM 消息** |

## 关键接口（从代码提取，注明文件:行）

> 「用途」列前缀标注 **只读 / 写**。路径相对 `repos/chaoxing-sign/`。

| 用途 | 方法 | URL / 路径 | 关键参数 | 出处 |
|---|---|---|---|---|
| 【写】登录（老 API，明文） | GET | `https://passport2.chaoxing.com/api/login` | `name=<手机号>`、`pwd=<密码明文>`、`schoolid=`、`verify=` | `server/protocol/cx/index.ts:99-106`（`login()` L97-118） |
| 【只读】取用户头像/站点名 | GET | `http://i.chaoxing.com/base?t=<ts>` | 解析 `.head-img[src]`、`#siteName[title]` | `parseUserInfo()` L126-138，URL L133 |
| 【只读】课程列表 | POST | `http://mooc1-1.chaoxing.com/visit/courselistdata` | body：`courseType=1&courseFolderId=0&courseFolderSize=0` | `getCourseList()` L140-177，URL L148-155 |
| 【只读】课程活动流（签到/作业/通知/投票等全部类型） | GET | `https://mobilelearn.chaoxing.com/v2/apis/active/student/activelist` | `fid=<schoolid>`、`courseId`、`classId`、`_=<ts>` | `getActivityList()` L179-190 |
| 【只读】活动详情 | GET | `https://mobilelearn.chaoxing.com/newsign/signDetail` | `activePrimaryId=<activityId>`、`type=1` | `getActivityDetail()` L195-204 |
| 【只读】全部课程的活动聚合 | — | 并发 5 路遍历 `courseList` 调 `getActivityList`，再按 `type`/`status` 过滤 | `mapLimit(courseList, 5, ...)` | `getAllActivity()` L417-430 |
| 【只读】取 IM token/uid | GET | `https://im.chaoxing.com/webim/me` | 解析 `#myToken`、`#myTuid`、`#myName` | `getWebIM()` L541-553 |
| 【只读】云盘文件列表（仅取签到照片） | GET | `https://pan-yz.chaoxing.com/api/getMyDirAndFiles` | `puid=42736002&fldid=&page=1&size=100&addrec=0&showCollect=1&_token=3d44eb8928f52b391398035f530c4155m` | `getPhotoFile()` L555-559 |
| 【写】预签到（位置签到必备） | GET | `https://mobilelearn.chaoxing.com/newsign/preSign` | `courseId`、`classId`、`activePrimaryId`、`general=1`、`sys=1`、`ls=1`、`appType=15`、`uid`、`isTeacherViewOpen=0`，二维码刷新时加 `rcode` | `preSign()` L209-262，URL L210 |
| 【写】预签到辅助 1 | GET | `https://mobilelearn.chaoxing.com/pptSign/analysis` | `vs=1`、`DB_STRATEGY=RANDOM`、`aid` | `preSign()` L230-240 |
| 【写】预签到辅助 2 | GET | `https://mobilelearn.chaoxing.com/pptSign/analysis2` | `DB_STRATEGY=RANDOM`、`code=<从 analysis 页面正则提取>` | `preSign()` L242-251 |
| 【写】提交签到（统一出口） | GET | `https://mobilelearn.chaoxing.com/pptSign/stuSignajax` | 见下面 5 个 `sign*` 方法；返回 `success`/`您已签到过了`/`success2`(过期) | `stuSign()` L267-279 |
| 【写】签到码/手势码校验 | GET | `https://mobilelearn.chaoxing.com/widget/sign/pcStuSignController/checkSignCode` | `activeId`、`signCode`；`result !== 1` 即失败 | `signCode()` L296-326、`signGesture()` L328-358 |
| 【写】普通签到 | GET | `pptSign/stuSignajax` | `activeId`、`uid`、`clientip=`、`latitude=-1`、`longitude=-1`、`appType=15`、`fid`、`name` | `signNormal()` L281-294 |
| 【写】位置签到 | GET | `pptSign/stuSignajax` | 追加 `address`、`latitude`、`longitude`、`ifTiJiao=1`、`validate=` | `signLocation()` L376-398 |
| 【写】二维码签到 | GET | `pptSign/stuSignajax` | 追加 `enc`、`useragent=` | `signQrCode()` L400-415 |
| 【写】拍照签到 | GET | `pptSign/stuSignajax` | 追加 `objectId=<云盘照片 id>` | `signPhoto()` L360-374 |

**对外 REST 接口**（`server/api/cx/**`，Nitro file-based routing）：

| 用途 | 方法 | 路径 | 说明 | 出处 |
|---|---|---|---|---|
| 【只读】课程列表（含落库） | GET | `/api/cx/courses?uid=` | 调 `getCourseList()` 后 upsert 到 `prisma.course` 并绑定账号 | `server/api/cx/courses/index.get.ts` |
| 【只读】课程活动列表 | POST | `/api/cx/courses/[cid]/activities` | body `{ course, uid }`，调 `getActivityList(course)` | `server/api/cx/courses/[cid]/activities/index.post.ts` |
| 【只读】账号列表 | GET | `/api/cx/accounts?uid=` | 含「登录超 7 天自动重登」逻辑 | `server/api/cx/accounts/index.get.ts` |
| 【只读】签到历史 | POST | `/api/cx/accounts/[uid]/sign_history` | 读 `prisma.signLog` | `server/api/cx/accounts/[uid]/sign_history.post.ts` |
| 【写】登录 | POST | `/api/cx/login` | body `{username,password}`；单账号最多绑 6 个超星号 | `server/api/cx/login.post.ts` |
| 【写】登出 | POST | `/api/cx/logout` | 关 IM 连接 + 删库 | `server/api/cx/logout.post.ts` |
| 【写】按课程签到 | POST | `/api/cx/courses/[cid]/sign` | `signByCourse(course)` | `server/api/cx/courses/[cid]/sign.post.ts` |
| 【写】按活动签到 | POST | `/api/cx/courses/[cid]/activities/[aid]/sign` | `signByActivity(course, activity)` | 同目录 |
| 【写】一键全签 | POST | `/api/cx/accounts/[uid]/sign_all` | `oneClickSign(setting)` | `server/api/cx/accounts/[uid]/sign_all.post.ts` |
| 【写】开启自动监听 | POST | `/api/cx/accounts/[uid]/monitor` | 建环信连接 + `handleListen()` | `server/api/cx/accounts/[uid]/monitor.post.ts` |
| 【写】手动签到码/手势码 | POST | `/api/cx/accounts/[uid]/sign_by_code`、`sign_by_gesture`、`sign_by_qrcode` | — | 同目录 |
| — | — | `/api/cx/courses/[cid].get.ts` | **空文件（0 字节）**，路由未实现 | 实测 `wc -c` = 0 |

## 登录与会话

- 登录方式（账号密码 / 短信 / 扫码 / cookie 导入）：**仅账号密码**，且只接受中国大陆手机号（`/^1[3-9]\d{9}$/` 正则校验，`index.ts:98`）。**无短信、无扫码**。cookie 导入是「间接支持」——`cxAccount.cookies` 存在 Prisma 里，中间件可直接重建 `CookieJar`（见下）。
- 是否 AES 加密、密钥：**没有加密**。`GET https://passport2.chaoxing.com/api/login?name=&pwd=&schoolid=&verify=`（`index.ts:99-106`）—— 手机号与密码都是明文 query。这与 FxxkStar（DES）/chaoxing-cli、yatori（AES-CBC）完全不同，是**最老的 `passport2/api/login` 通道**，2024 年后大概率已失效，复用前必须验证。
- 会话持久化方式：**PostgreSQL + Prisma**。登录成功后把整个 `CookieJar` 序列化成 JSON 存 `cxAccount.cookies`（`server/api/cx/login.post.ts`），中间件 `server/middleware/2.cx.ts` 在每次请求时按 `uid` 从库里取 cookie，逐条 `Cookie.fromJSON` 后 `cookieJar.setCookie(cookie, 'https://'+domain)` 重建会话；同时内存里有一份 `CXMap`（`Map<uid, Cx>`）做热缓存。另有「上次登录 > 7 天则自动重登」策略（`accounts/index.get.ts`）。
- 关键文件：`server/protocol/cx/index.ts`（协议全部）、`server/protocol/cx/cx.d.ts`（`CX.User`/`CX.Course`/`CX.ActivityDetail`/`CX.LoginResult` 类型）、`server/middleware/2.cx.ts`（会话重建）、`server/utils/monitor.ts`（IM 监听 → 自动签到）、`constants/cx.ts`（活动/签到类型枚举）。

## 架构与工程质量

- 目录结构：标准 Nuxt 3 全栈 —— `pages/` + `components/`（Vue 前端）、`server/api/cx/**`（REST）、`server/protocol/cx` + `server/protocol/easemob`（协议层）、`server/middleware/`（0.prisma / 1.auth / 2.cx 三层）、`prisma/schema.prisma`（账号/课程/签到日志/设置）。
- **协议层设计是本批最好的**：`Cx` 类一个账号一个实例，持有自己的 `CookieJar` 与 `got` 实例，`getCookie()/setCookie()` 显式暴露（L71-95），`CXMap` 做实例池（L562-566）。想只复用协议，只需 copy `server/protocol/cx/` 一个目录 + `tough-cookie`/`got`/`cheerio` 三个依赖。
- 依赖：`got`（HTTP + CookieJar）、`tough-cookie`、`cheerio`、`@kuizuo/utils`（`qsParse`/`qsStringify`/`sleep`/`timestamp`）、`easemob-websdk` + `ws` + `jsdom`（IM，需要 jsdom 伪造 `window`/`navigator`）、`@prisma/client`、`next-auth`（`@sidebase/nuxt-auth`）、`async`（`mapLimit`）。
- 测试：`vitest`，3 个测试文件 —— `server/protocol/cx/index.test.ts`、`im.test.ts`、`pan.test.ts`、`easemob/index.test.ts`。但 `pan.test.ts` 与 `cx/index.test.ts` 都**直连真实账号**（读 `process.env.CX_USERNAME`/`CX_PASSWORD`），属于手工冒烟测试，不能进 CI。
- 文档质量：README 只讲部署（Postgres + PM2 + Nginx），无接口文档；协议细节全靠读代码。`content/help.md` 是给最终用户的使用帮助，不含协议。
- 工程问题（实读发现）：
  - **枚举重复定义**：`constants/cx.ts:1-46` 与 `server/protocol/cx/index.ts:8-40` 各有一份完全相同的 `ActivityTypeEnum`/`ActivityStatusEnum`/`SignTypeEnum`/`signTypeMap`，存在漂移风险。
  - **`server/api/cx/courses/[cid].get.ts` 是 0 字节空文件**，路由存在但无实现。
  - `getPhotoFile()` 的 `puid=42736002` 与 `_token=3d44eb...` 是**硬编码他人账号**（L556），对任何其他账号都无效。
  - `handleSign()` 里 `Gesture`/`Code`/`QRCode` 三种直接 `return '失败'`（L523-534），说明自动签到实际只支持普通/位置/拍照三类。
  - 登录密码**明文存库**（`cxAccount.password`），仅在 API 响应里用 `omit(account,'password')` 剔除；安全模型偏弱。

## 可复用性评估

**优点**

- **只读接口虽少但质量高**：`getCourseList()`（L140）、`getActivityList()`（L179）、`getActivityDetail()`（L195）、`getAllActivity()`（L417）、`getWebIM()`（L541）—— 5 个方法即可拿到「课程 + 全类型活动流（含签到/作业/通知/投票）+ IM 凭证」，且全部是 GET/POST 查询，不改服务端状态。
- **活动流是本批唯一「跨课程聚合」的只读能力**：`getAllActivity()` 用 `mapLimit(courseList, 5, ...)` 并发拉所有课程的活动再 `flat()` + 过滤，做「今日有哪些课有活动/通知」很直接。
- **协议层可直接摘出来**：`server/protocol/cx/` 目录自包含，不依赖 Prisma、不依赖 Nuxt，`Cx` 类可单独 `new Cx({username,password})` 使用。
- **IM 长连接方案完整**：`getWebIM()` + `createIMConnection()`（环信 appKey `cx-dev#cxstudy`）给出了一条**实时接收学习通消息**的可行路径，这对「通知推送」类需求有参考价值。
- **类型定义齐全**：`cx.d.ts` 把 `CX.ActivityDetail` 的几十个字段（`otherId`/`ifPhoto`/`ifRefreshEwm`/`code`/`enc`/`status`/`activeType`…）都声明了，是理解活动结构的现成字典。

**局限 / 坑**

- **必须避开的部分**：`preSign()`（L209，含 `pptSign/analysis`/`analysis2` 两条「必要请求」）、`stuSign()`（L267）、`signNormal`/`signCode`/`signGesture`/`signPhoto`/`signLocation`/`signQrCode`（L281-415）、`signByCourse`/`signByActivity`/`oneClickSign`/`handleSign`（L432-539），以及所有 `/api/cx/**/sign*`、`/monitor` 路由 —— **全是签到写操作**。`getPhotoFile()` 虽只读，但用途是给拍照签到供图，也应避开。
- **登录通道基本不可用**：明文 `GET passport2/api/login` 是 2018 年前后的老接口，2024 年后超星已改为 AES-CBC（见 chaoxing-cli / yatori 卡片）。**登录需换实现，但登录成功后的只读接口仍然有效**。
- **无章节/任务点/作业/考试**：四大块全空，做「信息获取」只能拿到课程名和活动流，拿不到学习内容。
- **强依赖 PostgreSQL + Prisma + next-auth**：想复用协议层要先把这些剥掉（好在协议层本身不依赖它们）。
- **无通知正文**：`Notice = 45` 只是枚举值，没有对应的通知列表/详情接口。
- **单作者、2024 年后无更新、测试靠真实账号**：作为协议参考好，作为生产依赖风险高。

## 结论

**只读可用面 = 课程列表 + 活动流 + IM 凭证**。推荐复用 `getCourseList()`、`getActivityList()`、`getActivityDetail()`、`getAllActivity()`、`getWebIM()` 这 5 个方法（以及 `cx.d.ts` 的类型定义、`constants/cx.ts` 的活动类型枚举），它们能提供「某课程有哪些活动、活动是什么类型、什么时候结束」这一层信息——**其中 `ActivityTypeEnum.Notice = 45` 是本批唯一把「通知」当作活动类型来读的线索**，配合 `activelist` 或许能拿到通知类条目，但需实测验证（仓库未实现对应 UI，属未验证）。签到链路（`preSign` → `analysis` → `stuSign`）与登录（明文 `api/login`）**必须完全避开**。
