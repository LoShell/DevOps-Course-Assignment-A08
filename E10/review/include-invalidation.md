# E10 include-invalidation

> 最终状态：实验与个人贡献已合入main（PR #34）；下文SHA、日志、计时、CI及未完成项描述保留当轮历史。后续共同收尾见 [统一状态](../../E12/STATUS.md)。

负责人：范从钰 241250071。状态：已完成实测、证据归档与本地 SHA-256 校验；个人 PR/CI 待后续提交。

## 问题与机制

本专项验证本地头文件直接或间接 include 变化是否使历史依赖图失效。教学实现的缓存键覆盖本地 `.c`、`.h` 文件的预处理指令、Make 配方、编译 flags 与编译器版本。键完全一致时复用历史 actual 图；任一相关字段变化时，保守刷新 `main.o`、`helper.o`，再与全量扫描结果比较。

该策略优先保证正确性而非最小刷新：即使 `helper.o` 未直接受间接 include 影响，也会被刷新。实际依赖通过 GCC `-MM` 采集，并在 E10 场景中保留真实 BuildChecker 动态证据进行交叉核对。

## 独立预期与个人改动

课程基线覆盖 unchanged、body、include、declaration、flags、header 六类变化；本人额外覆盖“`config.h` 间接包含 `extra.h`”这一输入。

新增文件：`labs/e8e10/test_e10_241250071.py`。
测试方法：`test_indirect_include_refreshes_cache_and_adds_exact_missing_edge`。
个人测试提交：`20c37e00077442a60824eb798c1a992b21a29d98`。

测试中 C0 先建立基线，C1 将 `config.h` 改为包含 `extra.h`，同时保留 `#define VALUE 1`。

独立预期为：

1. `main.o` 实际依赖新增 `extra.h`，精确为 `config.h`、`extra.h`、`main.c`。
2. 新增且仅新增 `MISSING(main.o, extra.h)`。
3. 缓存键失效；两个对象刷新，`reused=[]`。
4. 增量与全量的 actual、declared、findings 三个集合严格一致。

## 真实验证与证据

基线源码 SHA：`4259202a6ad3f5f8da4bb8a38813a3a897300cb9`；OUT：`work/e10-A-manual.ss4ze8`。六类场景各执行 5 次，合计 30 对增量/全量结果均通过。未变化输入、仅函数体变化和仅声明变化均复用两个对象；include、flags、header 变化均刷新两个对象。

个人 OUT：`work/e10-A-manual.zAv9AM`。C1 为 `fe2c6479a769fa08e25932c70506cf83e2979769`。实际结果为：

- `P1 actual`：`main.o -> [config.h, extra.h, main.c]`，`helper.o -> [helper.c]`。
- `P1 added`：`[[MISSING, main.o, extra.h]]`。
- `P1 refreshed`：`[main.o, helper.o]`。
- `P1 reused`：`[]`。
- `E10_PERSONAL_GATE_PASS pairs=5`，退出码 0。

定向测试 1 项通过、完整回归 17 项通过，退出码均为 0。日志目录为 `work/e10-A-manual.zAv9AM`；归档及本地校验信息见 `E10/records/241250071.md`。

## 局限

结论限于本次小型单目录、显式 Make 规则和 GCC `-MM` 教学输入。当前实现采用全对象保守刷新，未验证复杂宏展开、并行构建、符号链接、多目录项目或最小反向依赖失效。
