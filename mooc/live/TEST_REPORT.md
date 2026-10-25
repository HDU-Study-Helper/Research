# 中国大学 MOOC 只读 API 实测

时间：2026-10-25 01:05（UTC+08:00）。用户授权扫码登录及部分 API 测试。使用官方首页二维码登录，后台浏览器持续运行直至观察到官方扫码状态变化和 STUDY_INFO cookie，保存本地会话后正常结束。没有使用密码。

## 结果

| 接口 | 测试范围 | 结果 |
| --- | --- | --- |
| `learnerCourseRpcBean.getMyLearnedCoursePanelList.rpc` | 表单 type=30，p=1，psize=8，courseType=1 | HTTP 200、业务 code=0；首页 3 个源条目；结构 result.result + pagination |
| 同上 | courseType=2 | HTTP 200、业务 code=0；首页 3 个源条目；不能直接将两个范围相加当作去重课程总数 |
| `courseBean.getLastLearnedMocTermDto.rpc` | 1 个普通 MOOC 样本，表单 termId，课程对应 Referer | HTTP 200、code=0；result 含 lastLearnUnitId、mocTermDto；响应约 17 KB |
| 同上 | 1 个 SPOC 范围样本，同请求形式 | HTTP 200、code=0；返回 DTO 约 1.9 KB，但目录数组为空；不能推断无任务或完整覆盖了源课程 |

普通 MOOC 样本递归结构统计：chapters 数组共 1 条，lessons 6 条，units 18 条，quizs 1 条；识别到 2 个截止/结束时间相关字段。未观察到 homeworks/exams 数组条目。统计是响应结构检查，不代表作业/考试业务范围验收；contentType 计数来自所有递归节点，不能解释为互斥任务数量。

## 请求形式差异

第一轮 `getLastLearnedMocTermDto` 使用 JSON `{termId}`、首页 Referer，HTTP 200 且 code=0，但 result 为空；`getMocTermDto` 使用表单 termId/gatewayType=3 回退，返回 code=-1007。

第二轮同时调整为：表单 termId + 对应课程学习页 Referer，随后 `getLastLearnedMocTermDto` 成功返回 DTO。由于同时改变两个条件，**不能单独证明问题只由 JSON 或 Referer 引起**；可以确认这一表单与 Referer 组合在本会话有效。最终 JSON 记录保留成功轮次，此文保留首轮失败观察。未进一步重复请求做因素拆分。

## 扫码问题结论修正

此前手机端多次提示失效，但本次保持后台登录进程后成功：轮询观察到 codeStatus 从 0 变为 1，随后出现登录 cookie。足以说明本环境可以完成扫码登录，不能继续将“环境不兼容/风控”作为已确认结论。此前失败的具体原因仍无法由现有证据确定。成功后浏览器保存会话并正常关闭是预期行为，不是扫码前停止。

## 范围与隐私

- 仅允许课程列表及两个课程 DTO 方法；请求串行，间隔至少 1.5 秒。没有报名、刷进度、开卷、申请作答、保存或提交。
- 没有测试完整作业正文、考试试卷、考试状态或平台公告；这些能力仍保持待验证。
- 登录状态在 `private/session.json`，目录 0700、文件 0600，已 gitignore；不展示、不输出、不发布会话文件。
- `readonly-results.json` 仅含接口状态、结构、数量、响应大小；没有课程名、用户标识、termId、题目、分数或 Cookie。
- `probe_readonly.mjs` 为可审查的独立读取脚本，没有调用候选仓库的完整 MCP 或主程序。

可复用脚本：`qr_login.mjs`、`probe_readonly.mjs`。本轮只核实有限样本，不将其扩大为全账号课程、作业、考试、通知全部可用。
