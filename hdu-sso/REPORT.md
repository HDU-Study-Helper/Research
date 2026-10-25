# HDU SSO 账密登录与正方教务单点接入研究

## 最新结果：教务与课表已验证

详见 [课表最小验证记录](TIMETABLE_CHECK.md)。已保留官方 HTTP service 参数，同时把服务器返回的已知同域教务跳转升级到 HTTPS 完成票据桥接、学生菜单及课表读取；全过程实际请求均为 HTTPS。2026–2027 第一学期课表接口返回 200 JSON、17 条安排与 3 条实践记录。仅复现 zfn_api 端点和表单，未运行 SDK 全部解析逻辑，也未验证其他业务。最新累计 27 GET、4 次认证 POST、1 次课表查询 POST。下文保留逐阶段结论，较早的“未验证教务”等描述已被本次结果更新。请立即修改临时密码。

## 结论与验证边界

公开源码表明，杭电 `sso.hdu.edu.cn` 的账密登录采用带流程状态的表单提交：读取 `execution` 与页面中的 `croypto`，对密码作 Base64 密钥解码 → AES-ECB / PKCS7 → Base64，再向 `/login` 提交。教务接入的关键线索为 **CAS `service` 指向 `newjw.hdu.edu.cn/sso/driot4login`**。先建立 SSO 会话，再让 CAS 为教务签发服务票据，由教务建立自己的登录会话。

**这不是当前官网实测成功结论。** 本轮对用户给定的两个入口各执行 1 次匿名 GET，都返回标注 `HTTP Proxy` 的 403；无 Location、无响应 Cookie。收到拦截后停止访问校方站点。未取得真实登录表单、页面脚本、重定向链或认证后的教务页面；未提交用户凭据。无法确认拦截来自校方、上游代理还是当前出口，不能据此判断账号状态。

用户所称“方正教务”，在本报告中按公开实现对应的**正方教务**描述；本轮没有官网厂商标识证据。

## 补充：普通浏览器请求头对照后 SSO 可访问

在用户追加允许尝试解决 403、仍禁止暴力测试后，于 2026-10-24 16:46:13 UTC 新增 **1 次匿名 GET**，仅访问同一 `https://sso.hdu.edu.cn/login`。固定普通浏览器 User-Agent，并设置常规 HTML Accept、Accept-Language；不跟随重定向、不重试、不提交凭据。

结果为 **HTTP 200**，`Content-Type: text/html;charset=UTF-8`，响应体 23124 字节；内存检查发现 `login-page-flowkey` 与 `login-croypto` 标记，未发现原 403 页的 `HTTP Proxy` 或 `Forbidden` 标记，响应 Cookie 名称为 `SESSION`。未持久化 Cookie 值、流程令牌或完整页面。元数据见 `evidence/browser-header-comparison.json`，采集工具为 `check_403.py`。

这修正了上文初轮访问受阻的环境结论：**常规浏览器请求头对照已能访问 SSO 登录页**。多个请求头同时变化，尚不能归因于某个特定头；也不能证明账号认证成功、教务入口可用或 CAS 授权链已跑通。环境中常见 HTTP_PROXY/HTTPS_PROXY/ALL_PROXY 变量未配置，但不能据此排除透明代理。没有轮换 IP、伪造来源 IP、枚举路径或绕过验证码。

截至此补充，累计校方站点请求 **3 次匿名 GET、0 次凭据提交**。前文第 5 节的两次请求表属于初轮记录。初轮“没有取得登录表单”的描述应结合本补充阅读：现已观察到正常登录页的两个关键标记，完整表单字段及当前前端加密脚本仍未核实。临时凭据仍未使用。

## 补充：教务授权尝试的当前结果

详见 [教务接入验证记录](AUTHORIZATION_CHECK.md)。后续按用户授权沿用浏览器请求头，教务菜单返回 302 到本地登录页；对公开源码已知的 HTTPS `/sso/driot4login` 进行匿名导航，观察到 **教务 → `https://cas.hdu.edu.cn/cas/login` → `https://sso.hdu.edu.cn/login`（200）**。service 在两次跳转中均明确为 `http://newjw.hdu.edu.cn/sso/driot4login`，因此它已从源码线索升级为当前官方重定向直接证据。

由于认证成功后可能携票跳转至明文 HTTP，已在提交凭据前停止，未擅自修改 service 或请求 HTTP 回调。当前是否存在浏览器 HSTS 安全升级、正式 HTTPS service，仍待确认。**累计 11 次匿名 GET、0 次凭据 POST，未完成教务登录。** 上文和第 5 节的请求数字均为各阶段历史记录，最新总数以本补充和验证记录为准。SSO 当前表单方法为 POST、action 为空；密码加密算法仍来自公开源码，尚未核实官网脚本。

## 最新补充：账密已验证，教务回调未消费

用户明确要求提交后，实际向 HTTPS SSO 发出 **1 次账密 POST**，得到 302、Cookie 名称 `SOURCEID_TGC`/`rg_objectid`，以及携带 `ticket` 参数的官方 HTTP 教务回调。这表明本次 SSO 认证成功并签发教务服务票据；公开实现的 AES-ECB/PKCS7 表单被本次服务端接受。没有跟随 HTTP 跳转，尚未建立或验证教务会话。

当前页面动态加载前端脚本，未直接确认官网算法源码；不能把本次认证成功表述成已完整审计当前加密实现。最新累计 **15 次 GET、1 次账密 POST**，详见 [更新后的验证记录](AUTHORIZATION_CHECK.md)。密码、票据和 Cookie 值未写入研究文件，但凭据通过执行工具的标准输入提交，不能保证不存在于工具会话记录中。**请立即修改临时密码，并视官方账号管理功能退出其他会话。** 下面各表及“凭据未使用”的文字是前阶段历史状态，最新状态以本补充为准。

## 1. 证据分级

| 事实或线索 | 依据 | 可信范围 |
|---|---|---|
| 两个指定入口返回 403 | 本轮匿名 GET；见 `evidence/entry-metadata.json` 与两个 HTML 文件 | 当前请求环境下直接观察 |
| `execution` 来自 `#login-page-flowkey` 文本 | 两个已读取的公开实现 | 源码一致，当前页面待核实；不代表两个完全独立的实现 |
| `croypto` 来自 `#login-croypto` 文本 | 同上 | 拼写确为 `croypto`，不要自行改成 `crypto` |
| 密码加密为 AES-ECB/PKCS7，密钥和结果均涉及 Base64 | 两个实现的 AES 源码 | 源码可确认，当前官网脚本待核实 |
| 教务 service 为 `http://newjw.hdu.edu.cn/sso/driot4login` | HDU-KillCourse `client/service.go:148–156` | 公开实现中的 HTTP 值；本轮没有请求或验证该地址 |
| 教务保存 `JSESSIONID` 与 `route` | HDU-KillCourse `client/client.go:127–141` | 实现所识别的名字，当前完整 Cookie 集合及属性未知 |
| CAS 向 service 回传 ticket，服务端验证后建立应用会话 | CAS 官方协议 | 协议解释；杭电服务端具体实现与验证端点未观察 |

## 2. 账密登录方式

### 2.1 状态与字段

按公开实现，客户端必须保持同一 Cookie jar，先 GET 登录页，再解析本次页面的流程参数。不能将旧页面的 execution、密钥和新会话拼接使用。

| 表单字段 | 公开实现中的来源或值 | 注意事项 |
|---|---|---|
| `username` | 用户提供的账号 | 不写日志 |
| `password` | 加密后的密码字符串 | 不是密码原文，也不是哈希；仍按敏感信息处理 |
| `execution` | `#login-page-flowkey` 文本 | 表单流程状态；不可硬编码或假定能重放 |
| `croypto` | `#login-croypto` 文本 | 作为 Base64 编码的 AES 密钥读取，并随表单提交 |
| `type` | `UsernamePassword` | 账密认证分支 |
| `_eventId` | `submit` | 流程事件 |
| `geolocation` | 空字符串 | 两个实现均如此，官网要求待核实 |
| `captcha_code` | HDU-KillCourse 传空；hduLib 未设置 | 存在版本/实现差异，不能推断当前无验证码 |

提交方法：`POST https://sso.hdu.edu.cn/login`，表单编码 `application/x-www-form-urlencoded`。如果实际入口带 service，应按当次真实表单 action、查询参数和隐藏字段保留 service，不混用不同入口生成的流程状态。

加密关系（协议说明，无真实凭据）：

```text
key = Base64Decode(croypto)
padded = PKCS7Pad(UTF8(password), block_size=16)
password_form = Base64Encode(AES_ECB_Encrypt(key, padded))
```

ECB 不使用 IV；AES 密钥长度由解码结果决定，不能从上述代码直接称为 AES-128。AES/PKCS7 处理必须按字节进行。页面加密不能替代 HTTPS；密钥随页面提供，不能将密文当作无敏感性的日志数据。

hduLib 的 `GenLoginReq` 名称容易误导：函数内部实际已发送登录 POST 并跟随跳转，并非仅构造请求。因此本轮只读源码，没有调用该函数或运行仓库测试。

### 2.2 成功判据

公开实现分别使用“最终 URL 不再含 SSO 域名”和“页面不再含统一认证字样”判断成功，这些判据过弱。无 service 时，成功页面本来可能仍位于 SSO 域名；错误页也可能在其他域名。

可靠验证应结合：无错误/验证码/风控页面、进入预期教务域、教务接入回调完成、目标菜单页出现已登录状态及学生角色。仅 HTTP 200、出现一个 Cookie 或离开 SSO 域名都不足以证明成功。不要为了成功判断额外访问成绩、个人资料等业务接口。

## 3. 如何让 SSO 登录态进入教务

### 3.1 公开代码体现的顺序

HDU-KillCourse 的 `CasPassWordLogin` 体现了两步：

1. GET/POST `https://sso.hdu.edu.cn/login`，建立 SSO 会话。
2. 同一客户端 GET 下列地址，并跟随正常认证跳转：

```text
https://sso.hdu.edu.cn/login?service=http%3A%2F%2Fnewjw.hdu.edu.cn%2Fsso%2Fdriot4login
```

上面是**源码原值的编码展示，不是已经验证可用或建议直接执行的链接**。历史源码采用 HTTP service。`http://…` 与 `https://…` 对 CAS 而言可能是不同 service，不能自行替换协议后断言等价；也不要为了找到能用的值循环尝试。后续应从可正常访问的官方教务入口观察一次实际跳转，以其给出的注册地址为准。若携票跳转降级到 HTTP，应在继续前人工确认安全的官方接入方式。

### 3.2 CAS 协议解释

```mermaid
sequenceDiagram
    participant B as 浏览器/同一会话客户端
    participant S as HDU SSO
    participant J as 教务接入 /sso/driot4login
    participant A as 教务应用 /jwglxt
    B->>S: GET /login，获取本次流程参数
    B->>S: POST 账密表单（最多一次）
    S-->>B: 建立 SSO 会话
    B->>S: GET /login?service=官方注册回调
    S-->>B: 按 CAS 协议跳转 service?ticket=脱敏值
    B->>J: 正常跟随携票回调
    Note over S,J: 教务后端验证票据（协议推断，本轮不可见）
    J-->>B: 建立教务会话并跳转
    B->>A: GET 目标菜单页
    A-->>B: 已登录学生菜单（本轮未验证）
```

CAS 的 ticket 绑定签发时的 service，并且只能验证一次。普通客户端应把 ticket 正常交给教务回调，不主动调用 CAS 验票接口，否则可能提前消耗票据。不能重放历史 ticket，也不能把 service 换成任意 URL 来获得新的应用授权。

SSO 身份认证、教务建立会话、教务授予已有学生角色，是三个相邻环节。这里的“授权教务”主要是已注册应用的单点登录，不等同于 OAuth 的 access_token/refresh_token 授权；目前材料未显示 OAuth scope/consent 流程。

### 3.3 会话与目标 URL

- SSO Cookie 用于向 SSO 证明已登录；教务 Cookie 用于访问教务。让标准 Cookie jar 按 Domain、Path、Secure 等属性管理，不手动把 SSO Cookie 复制到教务。
- `JSESSIONID` 和 `route` 仅是公开实现的线索。`route` 可能参与会话粘滞；当前具体含义、有效期、SameSite/HttpOnly/Secure 属性未确认。不能宣称这两个名字就是全部必需 Cookie。
- 用户提供的 `/jwglxt/xtgl/index_initMenu.html?...` 是应用菜单入口，公开实现的 CAS service 则是 `/sso/driot4login`。不能直接把菜单 URL 当作已注册 service。
- `jsdm=xs` 看起来是学生角色选择参数；不能赋予原本没有的权限。`_t` 从命名和数值看类似缓存时间参数，`echarts=1` 类似页面功能开关；这两项均未由当前页面脚本证实，也没有证据显示它们是认证凭据。

## 4. 与教务本地密码登录的区别

同一公开项目还有教务自身的登录路径：先 GET `/jwglxt/xtgl/login_slogin.html` 读取 `csrftoken`，GET `login_getPublicKey.html` 取得 RSA 公钥，再以 `yhm`、`mm`、`csrftoken` 提交。

这是另一条登录路径，**不是 SSO 的 AES 流程**，本轮没有访问这些端点，未确认两套系统密码是否相同。不能把用户提供的 SSO 密码拿去试教务本地登录。源码中的自动失败回退和重登录策略也不应照搬：会增加凭据提交次数与锁号风险。

## 5. 本轮实际请求与账号安全

采集时间：2026-10-24 16:40:06 UTC（返回页面标注 2026-10-25 00:40:06）。

| 操作 | 次数 | 结果 |
|---|---:|---|
| GET 用户给定的 SSO 入口 | 1 | 403；未跟随跳转 |
| GET 用户给定的教务完整入口 | 1 | 403；未跟随跳转 |
| 账号密码提交 | 0 | 用户提供的临时凭据未使用 |
| 教务回调 / 认证 API / 验票接口调用 | 0 | 仅静态阅读公开源码 |
| 课表、成绩、选课等业务请求 | 0 | 未执行 |

另使用公开搜索、GitHub 和 CAS 文档；两个 Git 仓库仅下载供静态阅读，未安装依赖、构建、测试或运行其程序。尤其没有运行抢课功能。

本轮未创建账号密码文件、登录 Cookie、ticket 或认证后的个人信息文件。聊天中的原始凭据仍属于敏感内容，不因没有登录就变得安全。**请调研结束后立即把临时密码改回仅你掌握的强密码，不要把新密码再次发送到聊天。** 如果平台提供“退出所有会话”，可一并执行；不能假定修改密码必然使所有旧会话失效。

## 6. 后续最小验证方式（本轮未执行）

当前结论足以解释公开实现与 CAS 接入原理；尚不足以交付“当前官网已跑通”的自动登录程序。若后续在正常可访问的官方浏览器环境验证，可采用以下边界：

1. 从官方教务入口开始一次正常导航，记录脱敏后的重定向路径，确认实际 service 的完整值与协议。出现 403/429/风控即停。
2. 仅当真实登录页正常显示时，核实当次 DOM、表单 action、`execution`、`croypto` 与页面实际加密脚本。不可跳过验证码或 MFA。
3. 最多提交一次正确凭据；账号/密码错误、验证码、账户冻结、未知响应均停止，不自动重试或回退到本地教务登录。
4. 只跟随预期官方域名的正常重定向，限制最大跳数；跨域 307/308 不应自动转发带密码的 POST。对携票 HTTP 降级先停止核实。
5. 回调完成后最多确认一次菜单页的已登录学生状态；日志仅记方法、域名、路径、状态码、Cookie 名称，不记录表单值、完整 Location、ticket、Cookie 值或页面中的个人信息。
6. 通过实际页面提供的退出入口结束本次会话，并修改临时密码。不要为了退出而探测猜测的注销地址。

待确认项：当前加密脚本及全部表单字段、教务当前注册 service、实际跳转/票据参数、Cookie 属性和会话寿命、验证码/MFA 条件、学生菜单成功标志、注销和密码修改是否撤销旧会话。

## 7. 可追溯来源

以下链接固定到本轮下载的提交。仓库源码描述的是作者实现，不是校方官方接口承诺。

- hduLib/hdu，提交 `ea1d7b34d5f3e3ed017a22d374415f3774c08e03`（提交时间 2025-10-13）：[SSO 表单实现](https://github.com/hduLib/hdu/blob/ea1d7b34d5f3e3ed017a22d374415f3774c08e03/sso/auth.go#L15)、[AES 实现](https://github.com/hduLib/hdu/blob/ea1d7b34d5f3e3ed017a22d374415f3774c08e03/sso/ecb.go#L9)。其测试目标是信息门户，不能作为教务已验证证据。
- cr4n5/HDU-KillCourse，提交 `2dae3e5bab0938f2f90dea9c27c34506c4221233`（提交时间 2026-09-09）：[账密到教务的调用顺序](https://github.com/cr4n5/HDU-KillCourse/blob/2dae3e5bab0938f2f90dea9c27c34506c4221233/pkg/login/login.go#L55)、[SSO 页面字段](https://github.com/cr4n5/HDU-KillCourse/blob/2dae3e5bab0938f2f90dea9c27c34506c4221233/client/service.go#L41)、[教务 service](https://github.com/cr4n5/HDU-KillCourse/blob/2dae3e5bab0938f2f90dea9c27c34506c4221233/client/service.go#L147)、[表单键名](https://github.com/cr4n5/HDU-KillCourse/blob/2dae3e5bab0938f2f90dea9c27c34506c4221233/client/req.go#L21)、[AES](https://github.com/cr4n5/HDU-KillCourse/blob/2dae3e5bab0938f2f90dea9c27c34506c4221233/util/aes.go#L8)、[Cookie jar 与保存逻辑](https://github.com/cr4n5/HDU-KillCourse/blob/2dae3e5bab0938f2f90dea9c27c34506c4221233/client/client.go#L39)。仅引用认证部分。
- [Apereo CAS 官方协议规范](https://apereo.github.io/cas/7.3.x/protocol/CAS-Protocol-Specification.html)：§2.1/2.2 登录及 service，§3.1 服务票据，§3.6 SSO Cookie。引用该规范不代表杭电部署的是 CAS 7.3 或已确认其具体 CAS 版本。
- 本地现场证据：`evidence/entry-metadata.json`、`evidence/sso-entry.html`、`evidence/jw-entry.html`。
