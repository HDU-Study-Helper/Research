# MoonShadowIllusion/chaoxing

| 项 | 内容 |
|---|---|
| 仓库地址 | https://github.com/MoonShadowIllusion/chaoxing |
| Star | 0（2026-10 抓取） |
| 主语言 | Python |
| License | 未声明 |
| 最近提交 | 2022-10-12 |
| 项目类型 | APP 协议逆向（面向 JSON API） |
| 与「信息获取」需求契合度 | ★★★☆☆（原评分 ★☆☆☆☆ 上调，见下文） |
| 代码规模 | 3 个文件，约 206 行（`User.py` 114 + `Course.py` ~76 + `main.py` 16 空模板） |

> ⚠️ 诚实说明：初筛时因"0 星 + 体量极小"评为 ★☆☆☆☆。实际读完代码后**上调**——它逆向的是学习通**移动端 `gas/*` JSON API**，是本调研中数据形态最干净的一条路径（不返回 HTML）。这个发现的价值高于其 Star 数。

## 一句话定位

用**APP 端 DES-ECB 登录**换取会话，然后走 `mooc1-api.chaoxing.com/gas/*` 系列 **纯 JSON 接口**拿课程、班级、章节、任务点——完全不解析 HTML。

## 覆盖的信息域

| 业务域 | 支持 | 实现方式（接口/页面解析） | 备注 |
|---|---|---|---|
| 课程列表 | ✅ | `GET mooc1-api.chaoxing.com/mycourse/backclazzdata?view=json` | 取 `channelList` |
| 章节与任务点 | ✅ | `GET gas/clazz`（课程详情含 `knowledge.fields`）→ `GET gas/knowledge`（章节下 `card`） | **JSON，带 `fields` 字段选择** |
| 作业列表/详情 | ❌ | — | 未实现（但 `gas` 家族可能也有） |
| 考试安排 | ❌ | — | |
| 通知 | ❌ | — | |
| 课程资料 | ❌ | — | |
| 课表 | ❌ | — | |
| 云盘 | ❌ | — | |
| 消息/IM | ❌ | — | |

## 关键接口（从代码提取）

| 用途 | 方法 | URL / 路径 | 关键参数 | 出处 |
|---|---|---|---|---|
| **APP 端登录** | POST | `https://passport2-api.chaoxing.com/v11/loginregister` | `logininfo=DES-ECB(JSON{uname,code})`、`loginType=1`、`roleSelect=true`；query `cx_xxt_passport=json` | `User.py:50-58` |
| 课程列表（JSON） | GET | `https://mooc1-api.chaoxing.com/mycourse/backclazzdata` | `view=json`、`mcode=""` | `User.py:75-77` → `res1['channelList']` |
| **课程详情（JSON）** | GET | `https://mooc1-api.chaoxing.com/gas/clazz` | `id`、`personid`、`view=json`、`fields=<超长字段表达式>` | `User.py:84-91` |
| **章节任务点（JSON）** | GET | `https://mooc1-api.chaoxing.com/gas/knowledge` | `id`、`courseid`、`view=json`、`fields=<超长字段表达式>` | `User.py:96-103` |

### `gas/*` 接口的 `fields` 参数（关键发现）

不用猜返回结构，客户端用 `fields` 表达式**精确声明**要哪些字段：

```
# gas/clazz 的 fields
id,bbsid,classscore,isstart,allowdownload,chatid,name,state,isfiled,visiblescore,begindate,
coursesetting.fields(id,courseid,hiddencoursecover,coursefacecheck),
course.fields(id,name,infocontent,objectid,app,bulletformat,mappingcourseid,imageurl,
teacherfactor,jobcount,knowledge.fields(id,name,indexOrder,parentnodeid,status,layer,label,
jobcount,begintime,endtime,attachment.fields(id,type,objectid,extension).type(video)))
```

```
# gas/knowledge 的 fields
id,parentnodeid,indexorder,label,layer,name,begintime,createtime,lastmodifytime,status,
jobUnfinishedCount,clickcount,openlock,
card.fields(id,knowledgeid,title,knowledgeTitile,description,cardorder).contentcard(all)
```

这意味着：

- `jobUnfinishedCount` = **该章节未完成任务点数**（进度信息）
- `knowledge.fields(...)` = 章节树可以**一次请求全拿**
- `attachment.fields(id,type,objectid,extension).type(video)` = 直接拿视频附件

这是一条**比解析 HTML 好得多的路径**，且 `yatori-go-core` 也用了同样的 `gas/clazz`、`gas/knowledge`（见 `projects/21-yatori-go-core.md`），两个独立项目互证，说明该接口族稳定可用。

### APP 端 DES 登录协议

```python
_login_info = json.dumps({"uname": username, "code": password})
# PKCS#5 填充到 8 字节
_key = "nmnua8WZ8YSgUUirbxxYgaZUCxBxGfAH"[:8]     # = "nmnua8WZ"
logininfo = DES_ECB(_key, pad8(_login_info)).hex().upper()
```

- 算法：**DES-ECB**（注意：不是网页端的 AES-CBC，两套协议完全不同）
- 密钥：`nmnua8WZ`（从 32 位常量截前 8 位）
- 编码：输出**大写十六进制**字符串
- 成功后：`POST` 返回 JSON，`GET` 其中的 `url` 字段来补全 cookie
- 出处：`User.py:24-58`

配套的 UA 是 Android 客户端标识（含 `com.chaoxing.mobile/ChaoXingStudy_3_6.0.4_android_phone_898_97`），说明这条路径需要伪装成 APP。

## 登录与会话

- 登录方式：账号密码（**APP 端** `loginregister`）
- 加密：DES-ECB，key=`nmnua8WZ`
- 会话持久化：内存 `requests.Session`
- 关键文件：`User.py:17-58`

## 架构与工程质量

- 目录结构：`User.py`（会话+请求）、`Course.py`（数据模型：`CourseSimple`/`Course`/`Knowledge`/`Card`）
- 依赖：`pyDes`、`requests`
- 测试：无
- 文档质量：无 README，但有 `__main__` 示例用法
- 一个刻意的怪设计：`User.__init__` 用 `sys._getframe` 检查调用栈，强制只能通过 `getInstance` 构造（`User.py:22-25`）——过度设计

## 可复用性评估

**优点**
- **`gas/*` JSON API 是本项目最大的贡献**：绕开了全部 HTML 解析
- `fields` 表达式可直接复制到自己的代码里
- APP 端 DES 登录协议完整可跑
- 依赖极少（`pyDes` + `requests`）

**局限 / 坑**
- **只有三件事**：登录、课程列表、课程/章节。**没有作业、没有考试、没有通知**——恰好缺本调研最核心的三块
- `fields` 表达式超长，硬编码在代码里，平台加字段就要改
- APP 端 UA 与 `device`/`schild` 指纹写死，风控升级后可能失效
- 2022 年后未维护
- 无 License
- `Course.py` 用 `data['channelList']`、`res['data'][0]['card']['data']` 这类下标硬索引，返回结构一变就崩

## 结论

**不作为主方案，但 `gas/*` 这一发现值得单独吸收。**

建议做法：以 `DanMo661/Xuexitong-mcp` 为主体（覆盖全），把本项目的 `gas/clazz` + `gas/knowledge` 作为**章节树的备选实现**——当 `studentcourse` 页面解析因改版失效时，`gas` JSON 是更好的 fallback。
