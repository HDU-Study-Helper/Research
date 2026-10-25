# joshleeeeee/nfu-helper-backend

| 项 | 内容 |
|---|---|
| 仓库地址 | https://github.com/joshleeeeee/nfu-helper-backend |
| Star | 1（2026-10 抓取） |
| 主语言 | Java（Spring Boot） |
| License | 未声明 |
| 最近提交 | 2025-04-22 |
| 项目类型 | 校园助手后端（含学习通作业查询） |
| 与「信息获取」需求契合度 | ★★☆☆☆ |
| 代码规模 | Maven 多模块，`src/main/java` 下 controller/service/http/model 分层 |

## 一句话定位

广州南方学院的校园助手后端（课表/学分/成绩 + **学习通作业查询**）。学习通部分是一个 Spring Boot 里的 `ChaoxingClient`，用网页端 AES 登录 + 解析课程/作业 HTML。

## 覆盖的信息域

| 业务域 | 支持 | 实现方式（接口/页面解析） | 备注 |
|---|---|---|---|
| 课程列表 | ✅ | `courselistdata` HTML 解析 | |
| 章节与任务点 | ❌ | — | |
| 作业列表 | ✅ | `mooc2/work/list` HTML 解析 | 有 `CourseWork` 模型 |
| 作业详情 | ❌ | — | 只到列表层 |
| 考试安排 | ❌ | — | |
| 通知 | ❌ | — | |
| 课程资料 | ❌ | — | |
| 课表 | ⚠️ | 走学校自己的教务系统，非学习通 | 与学习通无关 |
| 云盘 | ❌ | — | |

## 关键接口（从代码提取）

| 用途 | 方法 | URL | 关键参数 | 出处 |
|---|---|---|---|---|
| 登录 | POST | `https://passport2.chaoxing.com/fanyalogin` | AES(`uname`/`password`) | `constant/ChaoxingServiceConstant.java` |
| 课程列表 | GET | `https://mooc2-ans.chaoxing.com/mooc2-ans/visit/courselistdata` | — | 同上 `COURSE_LIST_DATA_URL` |
| 作业列表 | GET | `https://mooc1.chaoxing.com/mooc2/work/list` | — | 同上 `COURSE_WORK_LIST_URL` |
| AES 密钥 | — | — | `u2oh6Vu^HWe4_AES` | 同上 `CHAOXING_AES_KEY` |
| UA | — | — | `Mozilla/5.0 (Android 13; Mobile; rv:128.0) Gecko/128.0 Firefox/128.0` | 同上 `USER_AGENT`（伪装安卓 Firefox） |

对外暴露的 REST 接口：

| 用途 | 方法 | 路径 | 出处 |
|---|---|---|---|
| 查全部课程 | GET | `/chaoxing/courses` | `controller/ChaoxingController.java:44` |
| 查某课作业 | GET | `/chaoxing/course/works` | `controller/ChaoxingController.java:71` |

## 登录与会话

- 登录方式：账号密码（网页端 `fanyalogin`，AES）
- AES：`key = iv = u2oh6Vu^HWe4_AES`（与生态内其它项目完全一致，互相印证）
- 会话持久化：Spring 层管理（`UserService` + `StudentInfo`）
- 关键文件：`constant/ChaoxingServiceConstant.java`（**所有 URL 集中在此，很干净**）、`http/ChaoxingClient.java`

## 架构与工程质量

- 目录结构：标准 Spring Boot 分层（controller / service / http / model / constant）
- 模型：`CourseInfo`、`CourseMeta`、`CourseWork` 三个 VO，说明解析是有结构化的
- 依赖：Spring Boot、Maven
- 测试：无
- 文档质量：无 README，但代码组织清晰，常量类把所有 URL 集中管理是加分项

## 可复用性评估

**优点**
- 把学习通相关 URL/密钥**集中到一个常量接口**，是很好的工程习惯
- Java 生态里少见的、做只读作业查询的样例
- 有 `CourseWork` VO，说明它真的解析出了作业名/状态/截止时间

**局限 / 坑**
- **强耦合学校**：项目定位是 NFU（广州南方学院）助手，课表/成绩走学校自有系统，无法移植
- 只做到"作业列表"，**没有作业详情、没有考试、没有通知**
- 无 License，无文档，无测试
- 只有 1 星，几乎无人使用，接口失效也没人修
- 未处理 `enc` 家族（作业列表 `work/list` 不带 `workEnc`，可能只在特定条件下可用）

## 结论

**不推荐作为方案基础**，但可作为"Java 项目如何组织学习通客户端"的参考。真正的信息获取能力请用 A 类项目。

值得注意的是：它的 AES 密钥、登录 URL、课程/作业 URL 与其它 20+ 个项目**完全一致**，这从侧面证明了这套协议在 2025 年仍然稳定。
