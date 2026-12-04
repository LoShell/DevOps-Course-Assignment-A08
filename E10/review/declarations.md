# E10 declarations

> 最终状态：实验与个人贡献已合入main（PR #34）；下文SHA、日志、计时、CI及未完成项描述保留当轮历史。后续共同收尾见 [统一状态](../../E12/STATUS.md)。

负责人：邱莉扉 241250097。状态：本人声明专项实验、原始归档及电脑核验通过；个人PR https://github.com/LoShell/DevOps-Course-Assignment-A08/pull/29 已创建，CI以最终head的归档元数据为准。

<!-- E10-241250097-2026-12-01 -->

核心判断：复用actual不等于复用旧findings；每次必须重读声明，重新计算MD/RD。仅比较发现数量会漏掉“旧RD变成新MD但数量仍为1”的错误。

输入：独立macro样例，先声明main.c/unused.h/config.h，随后只撤销unused.h与config.h声明。预期actual不变，main.o声明仅main.c；从RD(main.o,unused.h)变为MD(main.o,config.h)，added/resolved分别精确对应，两个目标复用且无刷新。

实现：`labs/e8e10/test_e10_241250097.py`；已提交工具源码`50cfa694f317d57421a7bc8c231a8df7269687ec`。原实现无需修复，新增测试真实通过；未通过修改预期或mock制造成功。

结果：定向1项、完整回归17项通过；个人5对原始报告完整集合和独立常量预期均通过，实际Git输入差异仅Makefile。真实BuildChecker对象目标发现也仅MD(main.o,config.h)，clean/build退出0。

输入版本：base `595200fd8e550e208be7207bb16b379d9b7a100b` → target `70b09998198b81be13d8fb31533d2071bb62ab82`；动态trace `e6-08f1f1c8344d47f1999ccd90df6a5447`。基线源码`4259202a6ad3f5f8da4bb8a38813a3a897300cb9`另行保存，未与个人轮混用。

证据：`work/e10-A-manual.nJpXPR/personal/`，测试日志`work/e10-097-targeted-SLnwAuOP`、`work/e10-097-regression-dOZ7o8rV`；索引`E10/records/241250097-evidence-index.tsv`。个人性能full/inc=5.739687，是5次scan中位数比值。

边界：版本断言仅覆盖本轮报告与样例提交绑定，不证明E11外层/内部commit不一致的消费者拒绝契约；该专项仍需独立反例与核验。原始包下载与bundle恢复核验通过；报告提交后的CI另行按最终head核验。
