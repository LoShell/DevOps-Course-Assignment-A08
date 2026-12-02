# ADR：集成接口决策

编号：ADR-241250071-E11E12
日期：2026-12-01
作者：范从钰 241250071

## 问题

E11 需要把真实 BuildChecker 全量依赖图作为版本化缓存输入，再对目标提交执行增量检查；E12 需要跨组消费已有任务产物，同时避免把 A08 与 B08 的不同项目布局、不同提交或被篡改的 artifact 混淆。

## 候选方案

1. 只依据 Makefile 声明和文件时间戳复用旧图。
2. 在每次 target 上完全重跑，但不保留版本化阶段产物。
3. 使用真实 BuildChecker 图建立基线缓存，给每个阶段产物绑定 schema、commit、job、trace 与内容哈希，并由消费者验证。

## 采用方案与原因

采用方案 3。E11 的 base 快照先执行真实 BuildChecker 全量检查，并将对象目标的实际依赖投影为缓存输入；target 在增量扫描后再运行真实全量检查，要求两者 findings 一致。

所有 envelope 使用 `e11e12-1` schema，并带有 `job_id`、`trace_id`、`kind`、`commit`、`status`、`data` 和 artifact 清单。消费者通过 `check_envelope()` 检查 schema、状态、类型和 commit，读取文件时复算 SHA-256。

该方案可以拒绝旧提交报告。E11 中用 base commit 校验 target 的 incremental 报告，实际得到 `STALE_REPORT`。

## 输入输出字段

E11 A 轨的关键输入为 `mode=e11-a`、仓库路径、base commit、target commit。输出包括 `full-check.json`、`incremental-check.json`、`incremental-report.json` 和 `result.json`。

E12 B08 只读核验的关键输入为既有 job ID、阶段 artifact URI 与 manifest SHA-256。验证器检查：

- baseline 与 target commit；
- B08 目标名 `build/main.o`；
- actual、declared、findings 的精确依赖集合；
- repair 消费的 `incremental-check` URI 与 SHA-256；
- recheck 不含 `MISSING`；
- 程序输出由 `10` 变为 `11`。

## 兼容性与测试

A08 与 B08 的项目布局不同。A08 使用根目录 `main.o`、`helper.o`；B08 使用 `build/main.o`、`src/main.c`、`include/` 和 `bin/demo`。因此 E12 验证器不复用 A08 的目标名，而是显式绑定 B08 profile，并测试错误输入 `main.o` 时拒绝。

E11 个人测试验证间接 include 变化使缓存失效、真实 trace 中存在 `extra.h` 读取、增量与全量 findings 一致以及旧报告被拒绝。E12 个人测试验证 B08 profile 通过、A08 profile 被拒绝。E10、E11、E12 的实际结果与归档索引见个人报告及各实验 records。
