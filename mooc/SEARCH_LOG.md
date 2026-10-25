# 检索记录与证据边界

## 范围

目标平台是中国大学 MOOC：`www.icourse163.org`，含其 SPOC。超星学习通的 `chaoxing.com`、好大学在线 `cnmooc.org`、爱课程 `icourses.cn` 和网易云课堂均不自动视作同一平台。本轮新增代码、笔记、报告集中到 `research/mooc/`，复用 `research/repos/keqi/` 已有克隆，未覆盖旧 research 资料。

研究方式：公开网络检索 → 仓库 README → 浅克隆公开源码 → 静态核对实际调用及 commit。没有执行第三方项目、安装依赖、输入账户、抓取真实用户数据，也没有进行线上接口可用性测试。提交时间只是 Git 上游自报时间，不代表本轮在线验收日期。

## 检索词组

使用 web_search 检索，含以下方向；不是 GitHub 全量代码搜索：

- `GitHub 中国大学MOOC API 接口 逆向 课程 作业 考试 通知 icourse163`
- `site:github.com icourse163 API course homework exam crawler`
- `Gitee 中国大学MOOC API 接口 爬虫 作业 课程`
- `site:github.com icourse163 notice homework API`
- `icourse163 公告 爬虫`、`icourse163 getAllNotice`、`icourse163 getCourseNotice`
- `icourse163 notice RpcBean`、`icourse163 noticeBean`、`icourse163 announcement github`、`icourse163 getNotice`
- `github MOOC_reminder`、`github 中国大学MOOC 作业 提醒 API`

早期同时检索了超星只读 API/MCP，用于辨认已有目录的平台归属；超星结果没有计入中国大学 MOOC 的能力覆盖。

## 候选与直接来源

| 直接来源 | 本轮结果 |
| --- | --- |
| https://github.com/furina061006/MOOC_reminder | 从 Keqi THIRD_PARTY 定位后浅克隆并核实；主要推荐 |
| https://github.com/xxszyh/keqi | 已有克隆，阅读 MOOC 模块；GitHub API 确认公开仓库存在 |
| https://api.github.com/repos/xxszyh/keqi | 可访问；用于核对公开性和许可证元数据，不等于在线 RPC 验证 |
| https://github.com/K4F7/icourse163-mcp | 浅克隆核实；混合读写，不能直接当只读 MCP 使用 |
| https://raw.githubusercontent.com/K4F7/icourse163-mcp/main/README.md | README 明确列出 study_unit/save/submit，目录站的旧版只读简介不能代替源码 |
| https://github.com/Embers-of-the-Fire/icourse163-export | 浅克隆核实；DOM 导出工具，不是 HTTP API SDK |
| https://github.com/hello-youni/MOOC | 浅克隆核实；课程目录和文档/视频链接参考 |
| https://github.com/Rhilip/cn-mooc-dl | 浅克隆核实；中国大学 MOOC 适配器与历史 DWR 参考 |
| https://github.com/gweesin/MoocSpider | 浅克隆核实；有报名/提交行为，排除信息采集主方案 |
| https://gitee.com/shuaigechenli/Mooc_Downloader | 读取 README，资源下载器镜像线索，未核实完整代码 |
| https://raw.giteeusercontent.com/shuaigechenli/Mooc_Downloader/raw/master/README.md | Gitee raw 重定向后实际可访问的 README；自述长期未更新，指向 PyJun/Mooc_Downloader |
| https://github.com/PyJun/Mooc_Downloader | Gitee README 指向上游，补充线索；本轮未做完整源码审查，不额外推荐为作业/考试 API |
| https://raw.githubusercontent.com/hduLib/hdu/master/README.md | MOOC 功能为未勾选计划项，不能把搜到的关键词当实现 |
| https://github.com/cxh2959540834/mooc_helper_nice | 搜索命中；主旨答案查询，非本轮推荐的信息聚合服务 |
| https://github.com/whale4113/mooc-helper | 搜索命中；主旨答案查询，不作为只读课程/通知 API 推荐 |
| https://github.com/ginnnnnncc/GinsMooc | 搜索命中；主旨测验/作业/考试答案查询，排除主推荐 |

GitHub HTML 页面抓取多次被导航内容截断，随后采用 raw README 和本地 git 源码核实，未把截断网页当完整证据。Gitee raw 最初返回跨域跳转提示，跟进其给出的 raw.giteeusercontent.com 链接后取得 README。

## 通知检索的负面结果如何解释

在本轮检索及已审查源码中，没有定位到可推荐的中国大学 MOOC 教师公告/系统通知列表与正文读取模块。此结论是“本轮未找到”，不是“平台没有该接口”，也不是“互联网不存在此项目”。MOOC_reminder、Keqi 的通知主要是本地截止提醒，不能填补教师公告读取能力。

没有依赖搜索摘要给出星标、最近维护时间或在线可用性排名。最终报告按源码与任务匹配程度排序，历史资源工具明确列出局限。
