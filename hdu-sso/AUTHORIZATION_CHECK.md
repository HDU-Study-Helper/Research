# 教务单点接入验证记录

## 最新：单次账密提交结果

用户随后明确要求尝试提交密码。于 2026-10-24 16:51:55 UTC，沿用固定浏览器请求头，以新建会话 GET 带官方 service 的 SSO 登录页，再向同一 HTTPS URL **提交 1 次账密表单**。密码加密使用已审阅公开实现的 AES-ECB/PKCS7；当前页面通过 `frontend-addr` 动态加载 `/public/utils/loginNew.js`，因此此前只检查内联脚本不能确认算法，本轮未进一步下载前端包。

POST 返回 **302**，设置 Cookie 名称 `SOURCEID_TGC`、`rg_objectid`，Location 为 `http://newjw.hdu.edu.cn/sso/driot4login?ticket=…`。这构成本次账密认证成功并签发教务服务票据的直接证据，也间接验证了所用加密表单被本次服务端接受。**没有跟随该 HTTP 跳转，没有验证教务菜单，不能称为教务已登录。** 完整票据、Cookie 值及密码未写入研究文件，会话 Cookie 已从客户端内存清理；清理本地 Cookie 不等于服务端注销，票据未被客户端消费，不代表服务端会话立即失效。

最新证据为 `evidence/authorization-check.json`（已覆盖前一阶段的预检结果）。其中 `official_sso_links` 是脚本沿用此前已观察到的 service 构造的入口，不是本次重新提取的链接；`crypto_indicators=false` 仅代表内联脚本不含相应字符串，不能解释为加密不存在。

本阶段另做 3 次匿名登录页 GET 以确认动态脚本加载结构，加上最终会话 GET 和 POST。累计研究请求 **15 次 GET、1 次账密 POST**。不再继续认证或票据尝试。**请立即修改临时密码，并按账号管理页面提供的能力退出其他会话；不要将新密码发送到聊天。**

## 前阶段结果（历史记录）

沿用成功解除 403 的固定浏览器请求头，已验证教务入口可访问，并追踪到正确的统一认证登录页。**未完成账密认证与教务登录：当前官方跳转指定 HTTP 回调，已在提交凭据前停止。**

当前观察到的完整匿名入口链为：

```text
GET https://newjw.hdu.edu.cn/jwglxt/xtgl/index_initMenu.html?...  → 302
  /jwglxt/xtgl/login_slogin.html

GET https://newjw.hdu.edu.cn/sso/driot4login                 → 302
  https://cas.hdu.edu.cn/cas/login
    ?service=http%3A%2F%2Fnewjw.hdu.edu.cn%2Fsso%2Fdriot4login
                                                               → 302
  https://sso.hdu.edu.cn/login
    ?service=http%3A%2F%2Fnewjw.hdu.edu.cn%2Fsso%2Fdriot4login
                                                               → 200
```

CAS 兼容入口 `cas.hdu.edu.cn/cas/login` 会跳转到新的 SSO 入口，且保持 service 值。新 SSO 页面含 `login-croypto`、`login-page-flowkey` 标记，表单方法为 POST、action 为空，意味着按当前文档 URL 提交。仍未核实当前密码加密脚本。

## 为什么停止

官方实际指定的 service 是 `http://newjw.hdu.edu.cn/sso/driot4login`，与公开实现一致。按 CAS 协议，认证成功通常会将 ticket 附加在该回调上。如果直接跟随，有可能通过明文 HTTP 发送一次性票据。

本轮没有访问这个 HTTP 回调，没有发出携票请求；也没有将 service 自行替换成 HTTPS，因为 service 可能按完整 URL 注册和匹配。当前是否通过浏览器 HSTS 或其他机制安全升级、HTTPS service 是否正式注册，尚无证据。此风险在登录前已经确认，因此没有消耗一次账号认证来获取同样的结论。

后续要完成验证，需先确认官方支持的安全回调方式，例如浏览器实际 HSTS 升级行为或管理员确认的 HTTPS service。不需要重新提供密码，也不应直接重放或改写票据。

## 请求账本

本轮新增 8 次匿名 GET，0 次凭据 POST：

1. SSO `/login`：200，提取表单结构，不保存令牌。
2. 教务目标菜单：302，指向本地登录页。
3. 教务本地登录页：200，预检未识别绝对 SSO 链接。
4. 同一本地登录页：200，进一步提取导航结构，仍未找到 SSO 直接链接。
5. 已有公开源码明确记载的 HTTPS `/sso/driot4login`：302 到 CAS 兼容入口，首次因域名白名单限制停止。
6–8. 允许已实际观察到的官方 CAS 域名后，从 HTTPS 教务接入地址重新进行一次有限跳转链观察：教务 302 → CAS 302 → SSO 200。

请求之间存在针对解析与白名单的少量重复，未进行批量枚举、密码重试或账号认证。累计本研究校方站点请求为 11 次匿名 GET、0 次凭据提交。用户临时凭据未进入工具参数、文件或请求。

## 文件

- `evidence/flow-structure.json`：SSO 表单结构和教务菜单跳转。
- `evidence/authorization-check.json`：第一次官方登录链接预检结果，`credential_posts=0`。
- `evidence/jw-login-navigation.json`：本地登录页静态导航与资源路径。
- `evidence/callback-navigation.json`：首次观察到 CAS 域名的记录。
- `evidence/cas-entry-chain.json`：完整匿名教务 → CAS → SSO 跳转链，service 只保存协议、域名、路径与参数名。
- `inspect_flow.py`、`inspect_jw_link.py`：匿名页面结构检查工具。
- `verify_auth.py`：带安全停止条件的单次验证草稿，未成功走到认证阶段，不是已验证可用的登录工具。对本轮空凭据输入已增加提交前校验；当前脚本缺少实际验证码/MFA 确认等完整支持，后续运行前应先修订和核实。

所有会话 Cookie 仅在内存中使用，结束时清理，未保存完整登录页或认证后个人信息。**请将聊天中提供过的临时密码更换为仅你掌握的强密码；本轮没有使用它。**
