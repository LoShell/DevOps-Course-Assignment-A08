# E10 配置与证据完整性

> 最终状态：实验与个人贡献已合入main（PR #34）；下文SHA、日志、计时、CI及未完成项描述保留当轮历史。后续共同收尾见 [统一状态](../../E12/STATUS.md)。

负责人：叶原原（241250076）。

- 输入只改 Makefile 的 CFLAGS，从 `-O0` 到 `-O0 -DMODE=1`。独立预期为扫描键变化、两个对象刷新、实际依赖与声明集合保持原样。五次增量与全量都得到 `MISSING(main.o, config.h)` 和 `REDUNDANT(main.o, unused.h)`。
- 拒绝用例使用 `-O2`。实际收到 `UNSUPPORTED_FLAGS`，`rejected.json` 记录拒绝提交和完整旧文件哈希。恢复受支持配置后结果见 `recovered.json`，两个对象均复用。
- 回归在 `labs/e8e10/test_e10_241250076.py`。实际计时、运行身份和归档入口见 [E10 个人记录](../records/241250076.md)。
