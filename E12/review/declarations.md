# E12 declarations 修复输入链核验

> 最终状态：实验与个人贡献已合入main（PR #34）；下文SHA、日志、计时、CI及未完成项描述保留当轮历史。后续共同收尾见 [统一状态](../../E12/STATUS.md)。

状态：本人修复输入链专项完成，等待组长审阅；B08 同 job 部署来源确认及 E11-B 独立证据仍待小组补充。

- 核验工具源码：`fcd5ad47bb50379adfaab774b306bafe920fa7ab`；核验环境镜像：`sha256:94d1d1d65c9b3dd50165ca259fed9479eb0d03750ae8aff55104ad72cdf7650e`。这不是 B08 服务端运行源码或镜像证明。
- 本人 OUT：`work/e11e12-097-postcommit-IgzSYM1S`；核验结果 `e12-chain-verdict.json`；退出码0。
- 共同运行执行者：241250088 客户端，对接 B08 服务；097独立核验已有原始下载件，没有重复提交 job 或重启服务。
- job：`job-ce036ed08dc84d1681a5ea2fd4a38c18`；trace：`trace-9add02d5527045ee8e68ea93fb5ae174`。
- B08项目 base：`c9c8aead2c1cede2b6d0e66f4c74604b8d64ca0b`；target：`5348a9125827e1afcc79b2b2e51f78407b637b07`。
- 报告记录的 B08执行镜像：`sha256:87e144519b11dbbcda65a163c42c78d7804e58ff8b805bb9b3538f30fd3d9a9b`；来源尚需 B08同 job确认。
- 原始共同归档：`/root/devops-submissions/241250088/E12/cross-machine/run-39o1BY1l/E12-A08-B08-evidence.tar.gz`；SHA256 `8eb99883221b9b8f2047ef7585ab280f512b1cb247c4a955c6e6e50993037d33`。
- 本人安全子集原包：`/root/devops-submissions/241250097/E12/cross-machine/run-NjM2xo2A/E12-input-chain-evidence.tar.gz`；SHA256 `28741a482bccbf3646022bb9761e18a0c56ee5a32460954eeb198b2583b39e5e`。只复制公开接口/项目资料和下载证据，排除登录说明。
- PR：[个人 PR #29](https://github.com/LoShell/DevOps-Course-Assignment-A08/pull/29)。

独立预期：repair.data.input_report 必须精确指向同 job 的 incremental-check.json；实际字节的哈希与长度同时吻合；外层 commit、data.commit、请求 target 一致。两条 MD 为 build/main.o→include/config.h 和 include/version.h；补丁只在 Makefile 该目标声明追加它们，不能改配方或多添依赖。

核验结果：URI `artifact://job-ce036ed08dc84d1681a5ea2fd4a38c18/incremental-check.json`；SHA256 `f739d70623ecb9832e1eda7ff8eab258a3395de8a770327c6674f4f027d88bb8`；2785字节。对9份已下载产物逐一核验实际SHA/长度、原始HTTP 200及X-Content-SHA256、manifest及summary引用；检查阶段 job/trace/commit/image 一致；增量与 target-full findings 一致；repair edits 和实际补丁新增集合一致。

补丁 SHA256 `1b68c34c26877913aff3a6b587a7fb057865037c670586aa0b354ddbabf581df`。原始 recheck/validation 记录 accepted=true、patch_applies/build/test/header_change/no_missing 全true、findings为空，程序输出10→11。本轮未在B08重跑这些步骤；它们是共享任务的已保存结果。

```sh
python3 E12/verify_repair_chain_241250097.py --evidence /course/work/e12-097-shared-input-eF0xF9fL/input/E12-A08-rDs6Xknc --out /course/work/e11e12-097-postcommit-IgzSYM1S/e12-chain-verdict.json
```

脚本可离线复用，只读证据、要求新输出路径，失败退出1。另有7项契约回归覆盖内容变化、跨job及路径越界、错用fixed-md、重算哈希后的内层旧版本、长度、补丁额外变化、任务/镜像绑定；这些小夹具不冒充共同实测。它们与E11回归合计19项通过。

证据边界：manifest共161项，实际下载并独立核验9项，其余152项没有本地字节，未宣称审计全部trace、缓存、draft构建和最终完整报告。没有B08内部Git bundle或执行源码归档。`a289591e64d34144ed87656269bbc16b365fc78b`目前仅B08自述部署SHA，尚未按同job证实。E11-B独立验收不能由E12成功替代。

项目来源：Delario17/DevOps-Course-Assignment 的 E3/cases/mdfixer-target/fixture，B08的课程派生样例；目标新增版本头及--version分支。不是未经适配的A08 main.o/helper.o样例，也不宣称生产项目。B组依赖图与适配差异的全面核验归071；隔离服务恢复/失败查询归076。
