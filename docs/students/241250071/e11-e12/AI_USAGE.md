# AI 使用记录

成员：范从钰 241250071

## 使用范围

本人于 2026-12-01 使用 ChatGPT/Codex 辅助理解课程说明、核对 E10-E12 的命令顺序、设计个人测试、解释终端输出，并根据本人实际运行结果整理个人记录、专项审阅、ADR 和报告初稿。

共同骨架和教师参考实现来源于课程提供的 `Lab/lab10-12/DevOps_E11_E12/03_实验包`。AI 没有替代本人执行服务器命令、检查输出、Git 提交、下载归档或核对 SHA-256。

## 提供给 AI 的上下文与问题

本人提供的内容包括课程操作说明、仓库中 E10/E11/E12 的模板和测试计划、`pipeline.py` 接口逻辑、服务器实际输出、归档 SHA-256 以及 B08 已有任务的只读 API 返回。

主要问题包括：

- 如何设计“间接 include 变化导致缓存失效”的独立测试；
- 如何区分 Make 声明、GCC 扫描依赖与 BuildChecker strace 实际读取；
- 如何验证 E11 报告的 commit 绑定及 `STALE_REPORT` 拒绝；
- 如何在不重跑 B08 任务的前提下验证 E12 artifact、修复输入链与 A08/B08 项目布局差异；
- 如何如实记录 OUT、内部提交、job_id、trace_id、归档路径和 SHA-256。

## 采纳与人工核验

采纳的建议包括：

- E10 新增 `test_indirect_include_refreshes_cache_and_adds_exact_missing_edge`；
- E11 新增真实 Git 快照、真实 BuildChecker 图和 `STALE_REPORT` 拒绝测试；
- E12 新增只读 B08 artifact 验证器，检查 `build/main.o` profile、内容哈希、修复输入链、recheck 和程序输出；
- 每轮保存新 OUT、定向/完整测试日志、归档包和 SHA-256 清单。

所有结论均由本人在服务器实际执行并检查输出。本人还在 Windows PowerShell 中对下载文件重新计算 SHA-256，并与服务器 `SHA256SUMS.txt` 对照。AI 建议未被直接当作实验结论。

## 人工修改与实际验证

本人手动创建并修改以下个人测试或验证文件：

- `labs/e8e10/test_e10_241250071.py`
- `labs/e11e12/test_e11_241250071.py`
- `labs/e11e12/verify_e12_b08_241250071.py`
- `labs/e11e12/test_e12_241250071.py`

本人手动执行测试、提交 Git、建立 SSH 本地转发、下载归档、检查 SHA-256，并填写最终文档。本人未向 AI 提供 GitHub 密码、SSH 临时口令、2FA 验证码或其他凭据。

实际结果：

- E10 定向测试 1 项通过，完整回归 17 项通过；
- E11 定向测试 11 项通过，并正确拒绝 `STALE_REPORT`；
- E12 定向测试 2 项通过；
- E12 后完整 E11/E12 回归 13 项通过；
- E10、E11、E12 的已完成归档均已下载并完成本地 SHA-256 校验。

个人 PR：[ #30 ](https://github.com/LoShell/DevOps-Course-Assignment-A08/pull/30)。 最新 head SHA：`d0e9d8c8c4ac9be37dd5d4d8256dcac7ab7a93c4`。PR CI 三项均为 success：[46649414367](https://github.com/LoShell/DevOps-Course-Assignment-A08/actions/runs/46649414367)、[46649414585](https://github.com/LoShell/DevOps-Course-Assignment-A08/actions/runs/46649414585)、[46649414380](https://github.com/LoShell/DevOps-Course-Assignment-A08/actions/runs/46649414380)。暂不合并，等待组长最终审阅。
