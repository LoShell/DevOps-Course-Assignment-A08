# E11 配置异常集成

负责人：叶原原（241250076）。

在独立仓库中以同一 base 发起两次真实 `e11-a` 执行。受支持的 `-O1` 刷新两个对象，增量和全量发现一致。不受支持的 `-O2` 预期在目标扫描阶段退出 1，只有已完成的基线阶段产物。实际为 `FAILED / EXECUTION_FAILED / UNSUPPORTED_FLAGS`，前后两个 SHA-256 清单的 82 项完全一致。实际命令和输出见原包 `healthy-console.log`、`unsupported-console.log` 及旁边的命令、退出码文件。运行身份与归档见 [E11 个人记录](../records/241250076.md)。
