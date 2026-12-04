# E12 include-invalidation

> 最终状态：实验与个人贡献已合入main（PR #34）；下文SHA、日志、计时、CI及未完成项描述保留当轮历史。后续共同收尾见 [统一状态](../../E12/STATUS.md)。

负责人：范从钰 241250071。状态：已完成 B08 已有任务的只读联调核验、A08 适配差异测试、证据归档与本地 SHA-256 校验；未重跑 B08 job。

## 问题与机制

本专项检查跨组 E12 联调时，依赖图、报告版本和修复输入链是否能在不同项目布局下被正确解释。验证器只调用 B08 服务的 GET 接口，下载既有 job 的结果、阶段 envelope 与文件产物，并核验文件内容 SHA-256 与 artifact 清单 SHA-256 一致。

B08 不使用 A08 的根目录 `main.o`、`helper.o` 配置，而是使用 `build/main.o`、`src/main.c`、`include/` 与 `bin/demo`。因此适配逻辑必须显式绑定 B08 目标名和路径，拒绝错误的 A08 `main.o`，避免因名称混淆产生虚假的通过结果。

## 独立预期与个人改动

新增验证器：`labs/e11e12/verify_e12_b08_241250071.py`。
新增测试：`labs/e11e12/test_e12_241250071.py`。
个人测试源码 SHA：`12b26489625dc9b585f9716403e6854b8612d149`。

独立预期为：

1. B08 base 中 `build/main.o` 的实际依赖为 `include/common.h`、`include/config.h`、`src/main.c`，声明缺少 `include/config.h`。
2. target 新增 `include/version.h` 实际读取；增量与全量 findings 精确为缺少 `include/config.h` 和 `include/version.h`。
3. repair 必须消费同一 job 当前 target 的 `incremental-check` artifact，且 URI、内容哈希和 commit 一致。
4. repair 计划应补齐两条头文件声明，recheck 中不再存在 `MISSING`，程序输出应从 `10` 变为 `11`。
5. 若输入报告使用 A08 的 `main.o` 而非 B08 的 `build/main.o`，验证器必须拒绝。

## 真实验证与证据

读取的 B08 job 为 `job-ce036ed08dc84d1681a5ea2fd4a38c18`，状态 `SUCCEEDED`；trace_id 为 `trace-9add02d5527045ee8e68ea93fb5ae174`。base 为 `c9c8aead2c1cede2b6d0e66f4c74604b8d64ca0b`，target 为 `5348a9125827e1afcc79b2b2e51f78407b637b07`。

验证结果为：

- baseline actual：`build/main.o -> [include/common.h, include/config.h, src/main.c]`。
- target actual：`build/main.o -> [include/common.h, include/config.h, include/version.h, src/main.c]`。
- target declared：`build/main.o -> [include/common.h, src/main.c]`。
- 精确 findings：缺少 `include/config.h` 与 `include/version.h` 两项。
- repair 消费 `artifact://job-ce036ed08dc84d1681a5ea2fd4a38c18/incremental-check.json`，SHA-256 为 `f739d70623ecb9832e1eda7ff8eab258a3395de8a770327c6674f4f027d88bb8`。
- recheck findings 为空，程序输出由 `10` 变为 `11`。
- 验证器输出 `passed=true`，`E12_VERIFY_EXIT_CODE=0`。

定向测试 2 项通过；完整 E11/E12 回归 13 项通过，退出码均为 0。证据 OUT 为 `work/e12-B08-verify.h7zlZ3`，归档和本地校验信息见 `E12/records/241250071.md`。

## 边界与局限

本专项是 A08 对 B08 已有任务的只读验证，不声称本地执行了 B08 源码、DRAFT 流程或完整原始 strace。验证器核对 API 返回的 artifact URI、哈希、报告字段、修复输入链和程序输出；其结论仅覆盖本次 B08 目录化 C/Make 项目，不外推到任意项目布局或远端执行环境。
