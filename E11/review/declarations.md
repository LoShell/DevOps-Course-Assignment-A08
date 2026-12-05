# E11 declarations 专项核验

> 最终状态：实验与个人贡献已合入main（PR #34）；下文SHA、日志、计时、CI及未完成项描述保留当轮历史。后续共同收尾见 [统一状态](../../E12/STATUS.md)。

状态：本人专项完成，等待组长审阅；共同 E11-B 独立证据待 B 组交换。

- 测试源码：`fcd5ad47bb50379adfaab774b306bafe920fa7ab`；镜像：`course-e11e12:241250097` / `sha256:94d1d1d65c9b3dd50165ca259fed9479eb0d03750ae8aff55104ad72cdf7650e`。
- 修复前源码：`2f0186630703fa6d6f3cc9b2613ef4de581ce9aa`；OUT：`work/e11-097-before-fix-YBqFogUB`。
- 修复后 OUT：`work/e11e12-097-postcommit-IgzSYM1S`；持久化证据：`e11-evidence/`。
- 内部 base：`d0e590be373bcf1bee5d49de1161aed1fc1792ae`；target：`c7ec48e5856313508c30cef1a5e1a256bb4b406c`；只改 helper.c 函数体。
- job：`job-3033be5c587a4cd3bcb035fde540bcf2`；trace：`trace-885030d77e30421788075688b6c6a5a1`。
- 原包：`/root/devops-submissions/241250097/E11/personal/run-kznQDOlH/E11-before-and-after-evidence.tar.gz`。
- 原包 SHA256：`68fcb7ef2a03867ebc31bf2383d778f88e1933ff2141bc29ce99e1403fd7581c`；同目录含修复前/后源码归档、内部项目 bundle、核验日志和清单。
- PR：[个人 PR #29](https://github.com/LoShell/DevOps-Course-Assignment-A08/pull/29)；最新提交 CI 以 PR checks 和提交包内 ci-reference.json 为准，历史 E10 CI 不替代本次检查。

独立预期：真实 strace 实际图为 main.o→config.h/main.c、helper.o→helper.c；声明 main.o→main.c/unused.h、helper.o→helper.c；MD=config.h、RD=unused.h。body-only target 应复用2个对象，增量/目标全量一致。外层 target 正确而 data.commit=base 的报告必须 STALE_REPORT；缺少内层版本或结构错误必须 SCHEMA_MISMATCH。full-check 原始数据没有 commit，仍可接受。

真实反例：修复前重新计算文件哈希后，外层正确、内层过期的报告被 check_envelope 接受，reproducer 退出1。patch() 原有独立保护仍报 STALE_REPORT，不能据此声称旧代码可以绕过整个 MDFixer。修复新增内外层版本绑定、结构拒绝以及消费阶段类型校验；原合法测试夹具补齐 data.commit。

|案例|预期|修复前实际|修复后实际|
|---|---|---|---|
|current-incremental|接受|接受|接受|
|inner-commit-stale|STALE_REPORT|接受|STALE_REPORT|
|missing-inner-commit|SCHEMA_MISMATCH|接受|SCHEMA_MISMATCH|
|nonobject-data|SCHEMA_MISMATCH|接受|SCHEMA_MISMATCH|
|outer-commit-stale|STALE_REPORT|STALE_REPORT|STALE_REPORT|
|wrong-artifact-kind|ARTIFACT_TYPE_MISMATCH|ARTIFACT_TYPE_MISMATCH|ARTIFACT_TYPE_MISMATCH|
|fixed-md-current|接受|接受|接受|
|fixed-md-inner-stale|STALE_REPORT|接受|STALE_REPORT|
|full-check-without-data-commit|接受|接受|接受|
|nonobject-envelope|SCHEMA_MISMATCH|UNEXPECTED_EXCEPTION|SCHEMA_MISMATCH|
|wrong-content-hash|ARTIFACT_HASH_MISMATCH|ARTIFACT_HASH_MISMATCH|ARTIFACT_HASH_MISMATCH|

实际命令：容器使用 `--network none --cap-add SYS_PTRACE`，PYTHONPATH 包含 labs/e11e12、labs/e8e10、vendor 和 /app。

```sh
python3 -m unittest discover -s labs/e11e12 -p 'test_e1[12]_241250097.py' -v
python3 -m unittest discover -s labs/e11e12 -p 'test*.py' -v
python3 E11/verify_report_versions_241250097.py --out /course/work/e11e12-097-postcommit-IgzSYM1S/e11-evidence
```

定向8项通过（提交前，父提交+实际文件哈希已保存）；固定提交后完整19项通过；11项消费者案例全部符合预期，三个命令退出码均0。完整实际容器命令、stdout/stderr、退出码在原包内对应 *-command.txt / *.log / *-exit.txt。

故障保留：初次快照路径写为不存在的 course-support/e11e12；修正为实际跟踪路径。首次封存缺少 E11/personal 父目录，在测试通过后退出1；补建父目录封存现有输出，没有覆盖或重复实验。SSH操作失败日志随最终提交包提供。

共同引用：241250088 E11-A baseline 原包 `/root/devops-submissions/241250088/E11/baseline/run-boq3Ygkc/E11-A-baseline-evidence.tar.gz`，SHA256 `aac405bd820089915495418d717d385b9347f435c754d4699a996fe7393ee4ef`；本次独立校验其顶层清单。本文的版本反例、修复和持久化动态验证由097执行。fixed-md 案例为从本轮真实报告派生的契约案例，不代表 E11-B 流水线执行。
