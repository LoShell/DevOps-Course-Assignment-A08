# E11 include-invalidation

> 最终状态：实验与个人贡献已合入main（PR #34）；下文SHA、日志、计时、CI及未完成项描述保留当轮历史。后续共同收尾见 [统一状态](../../E12/STATUS.md)。

负责人：范从钰 241250071。状态：已完成 A 轨真实集成、版本绑定拒绝验证、原始证据归档与本地 SHA-256 校验；个人 PR/CI 待后续提交。

## 问题与机制

本专项验证间接 include 变化在 E11 版本化流水线中的传播。`pipeline.py` 对 base、target 分别创建 Git 提交快照；base 先运行真实 BuildChecker 全量检查，再把对象目标的实际依赖投影为缓存输入。target 的增量扫描结果必须与 target 的真实全量检查 findings 一致。

所有阶段 envelope 都带有 `schema_version`、`job_id`、`trace_id`、`kind`、`commit`、`status` 和 artifact 哈希。消费者使用 `check_envelope()` 校验报告属于当前目标提交；报告的 commit 不一致时拒绝为 `STALE_REPORT`，不能复用旧报告。

## 独立预期与个人改动

新增文件：`labs/e11e12/test_e11_241250071.py`。
测试方法：`test_indirect_include_updates_real_graph_and_rejects_stale_report`。
个人测试源码 SHA：`84df0c52d46b7ec37411240b5b57f7dabea5ccff`。

输入为 base 中的原始 `config.h`，以及 target 中新增的 `config.h -> extra.h` 间接包含。独立预期为：

1. target 的实际 `main.o` 图包含 `config.h`、`extra.h`、`main.c`。
2. `MISSING(main.o, extra.h)` 是新增且唯一的新增 finding。
3. 缓存失效，两个对象刷新、无复用。
4. target 增量与 target 全量的 findings 一致，真实 trace 中能回查 `extra.h` 读取。
5. 使用 base commit 校验 target 的 `incremental-check` envelope 时返回 `STALE_REPORT`。

## 真实验证与证据

个人 OUT：`work/e11-A-manual.uoVOFF`。base 为 `4639eec998dd8e30b368900e7202da6ac0a7036d`，target 为 `9494d88741a3c74af8ecb6f4d8852107e2c5fa53`。

运行结果为 `SUCCEEDED`，job_id 为 `job-335cfb5a4c754681b518935d429d5073`，trace_id 为 `trace-c52bcd8e190747ed95ebde40c441deab`。`incremental-report.json` 显示 `main.o` 的实际依赖为 `config.h`、`extra.h`、`main.c`，新增项仅为 `MISSING(main.o, extra.h)`，`main.o`、`helper.o` 均刷新且没有复用。

`target-full/actual-graph.json` 与 `target-full/findings.json` 是真实 BuildChecker 全量证据；`target-full/trace/` 可确认 `extra.h` 被读取。`stale-report-check.json` 记录了按 base 消费 target 报告的拒绝结果，实际和预期错误码均为 `STALE_REPORT`。

定向测试 11 项通过；后续完整回归 13 项通过，退出码均为 0。归档和本地校验信息见 `E11/records/241250071.md`。

## 局限

结论限制于 A 轨小型 C/Make 教学项目的两提交快照。当前验证说明报告 commit 绑定和真实图对照有效，不覆盖 B 轨实际 DRAFT 构建、生产级队列恢复、多个并发消费者或复杂多仓库依赖。
