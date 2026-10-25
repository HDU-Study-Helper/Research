# 源码快照清单

本轮检索日期：2026-10-25（环境时间）。新增仓库均采用 `git clone --depth 1`；未安装依赖或执行第三方项目，未修改源码。commit 时间是上游 Git 元数据，不表示接口已在线验证。

| 仓库 | 本地路径（相对 research） | 固定 commit | 分类 |
| --- | --- | --- | --- |
| [furina061006/MOOC_reminder](https://github.com/furina061006/MOOC_reminder) | `mooc/repos/furina061006__MOOC_reminder/` | `b64b85f7dc135f65cca352e49eb52f070818db3d` | 优先：任务信息获取，MIT |
| [xxszyh/keqi](https://github.com/xxszyh/keqi) | `repos/keqi/`（原有，复用） | `18aef738c878549b45efe57bd3419bd043b96280` | 优先：课程分页/任务聚合，MIT |
| [K4F7/icourse163-mcp](https://github.com/K4F7/icourse163-mcp) | `mooc/repos/icourse163-mcp/` | `dcff5e4114da6b43f759a5bf80001f00fd9c75b0` | 混合读写；仅接口证据；UNLICENSED |
| [Embers-of-the-Fire/icourse163-export](https://github.com/Embers-of-the-Fire/icourse163-export) | `mooc/repos/icourse163-export/` | `c139c905e0db3c7ce083b55b10124d9369389b59` | DOM 导出；README 声明 GPLv3 |
| [Rhilip/cn-mooc-dl](https://github.com/Rhilip/cn-mooc-dl) | `mooc/repos/Rhilip__cn-mooc-dl/` | `dfe89336c48dd818256508d706f89a54718454fc` | 历史目录/资源，MIT |
| [hello-youni/MOOC](https://github.com/hello-youni/MOOC) | `mooc/repos/hello-youni__MOOC/` | `1bc3776c6bdddd2df66bfa858fac1e413ec2fce5` | 历史目录/资源，Apache-2.0 |
| [gweesin/MoocSpider](https://github.com/gweesin/MoocSpider) | `mooc/repos/gweesin__MoocSpider/` | `5a3c0fb4c51004f63df5b92389d7f5d3464d3a1d` | 排除只读方案；有提交链；未发现许可证 |

源码目录供静态核查，不代表可以直接运行原主程序。尤其 MCP、MoocSpider 含写操作，旧下载器也可能触及所有单元详情。具体依据与固定源码行链接见 [notes](notes/)。

其他原有 `research/repos/` 仓库属于既有超星等资料，本轮未重新核实它们的全部内容；也没有移动、删除或覆盖它们。采用 `mooc/` 子目录防止混淆不同平台和同名仓库。
