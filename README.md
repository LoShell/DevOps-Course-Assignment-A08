# DevOps Course Assignment — A08

本仓库保存 A08 小组的 BuildChecker 课程作业、实现和实验记录。
配对 B08 仓库：<https://github.com/Delario17/DevOps-Course-Assignment>。

| 阶段 | 入口 | 当前状态 |
| --- | --- | --- |
| E2 | [需求与接口契约](E2/) | 保留历史成果 |
| E3 | [并行测试基线](E3/README.md) | 保留历史成果 |
| E4 | [可重复工程环境](E4/README.md) | 保留历史成果 |
| E5 | [复现说明](E5/README.md)、[人工分析报告](docs/e5-a.md) | 个人报告及专项 PR 已合并；跨成员原包核验通过，归档及交付收尾进行中 |
| E6 | [共同报告](docs/e6-a.md)、[阶段导航](E6/README.md) | 四人PR已合并；集成19项测试、原包核验与跨成员基线对照通过，准备打包提交 |
| E7 | [阶段导航](E7/README.md)、[共同报告](docs/e7-a.md) | 阶段收尾 PR 已合入 main，保留验证与 CI 证据 |
| E8 | [阶段导航](E8/README.md)、[共同报告](docs/e8-a.md) | 四人PR合并；16项集成回归、动态基线与复用通过，原包已核验；最终CI及PR #27合并、18轮原包核验完成；平台上传未记录 |
| E9 | [阶段导航](E9/README.md)、[共同报告](docs/e9-a.md) | C0—C3全量对照、最终动态重检和bundle核验通过；最终CI及PR #27合并、18轮原包核验完成；平台上传未记录 |

E5/E6 共同整合分支为 `a08/e5-e6`，协作见 [WORKFLOW](E5/WORKFLOW.md)。
E8/E9 共同整合分支为 `a08/e8-e9`，个人分支为 `a08/<学号>/e8-e9`，见 [本轮流程](E8/WORKFLOW.md) 和 [四人分工](E8/CONTRIBUTIONS.md)。
课程参考代码已由 [PR #4](https://github.com/LoShell/DevOps-Course-Assignment-A08/pull/4)
合并至 main；代码导入和 CI 通过不代表个人实验完成。

`services/buildchecker/` 保存服务实现与测试，`fixtures/md-rd/` 保存样例，
`scripts/` 保存入口和校验程序，`course-support/` 保存课程模板及 CI 材料。
这些源码由各阶段共用，不能因进入新阶段而删除。

在 Ubuntu 服务器各自学号目录执行实验，E5—E7 使用 `python3 scripts/course.py ...`，
按 Git 本地学号设置个人镜像；Makefile/Compose 保留为 E4 接口。
2 GiB ECS 依次构建和运行，不在共享 root 下设置全局 Git 作者或认证。
`work/` 原始证据不提交 Git，独立归档下载，见 [E5 提交检查表](E5/SUBMISSION.md)。

## E10—E12 准备

新增 [E10](E10/README.md)、[E11](E11/README.md)、[E12](E12/README.md) 实验与E11/E12集成实现；实验已完成，见 [统一状态](E12/STATUS.md)。协作约定见 [E12/WORKFLOW.md](E12/WORKFLOW.md)。

## E13–E14 准备

E10–E12 已经 PR #34 合并。E13 门禁通过，A08 E14 四服务实验及归档核验完成，候选待发布。共同分支 `a08/e13-e14`；当前结论与历史记录边界见 [统一状态](E13/STATUS.md)，后续发布事项见 [候选说明](E14/RELEASE_CANDIDATE.md)。


## E10–E12阶段收尾

E10–E12实验、原包核验和四人组合回归已完成；4518a20的三项CI通过，PR #34已合入main（1234012ddee812eadb06bbc9f7259a3e407ea6de）。课程平台上传状态未记录。 证据边界见[统一状态](E12/STATUS.md)。
