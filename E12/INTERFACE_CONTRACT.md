# e11e12-1 接口契约

|接口|请求/响应|状态码|
|---|---|---|
|POST /v1/jobs|idempotency_key、input(mode/repo/base/target/candidate等)；返回job_id/status|202，错误输入400，幂等冲突409|
|GET /v1/jobs/{job_id}|任务状态、trace_id、error|200，不存在404|
|GET /v1/jobs/{job_id}/artifacts|阶段清单与artifact URI/SHA256|200，结果未生成409|
|GET /v1/jobs/{job_id}/files/{相对路径}|产物文件与X-Content-SHA256|200，不存在或越界404|

任务状态 QUEUED、RUNNING、SUCCEEDED、FAILED、TIMED_OUT。输出 envelope 的 schema_version、job_id、trace_id、kind、commit、status、data、artifacts 为消费者依据。

artifact://job编号/相对路径 由该任务文件接口解析。MD消费需核对目标commit和内容哈希。基线与目标提交不同是正常的，必须记录两者。

真实项目适配时将仓库和候选准备到API服务器data/下。服务仅开放到本地，A/B通过SSH转发访问。

## 097版本与修复输入链补充（2026-12-01）

- incremental-check/fixed-md：data必须为对象且包含commit，envelope.commit和data.commit同时等于目标commit；缺字段/非对象报SCHEMA_MISMATCH，版本错报STALE_REPORT。
- full-check原始BuildChecker数据没有data.commit时继续接受；显式提供commit时仍要求一致。
- 消费前先按引用核验真实文件SHA256，再按路线校验kind；E12只能消费incremental-check，E11-B只能消费fixed-md。
- repair.data.input_report绑定同job artifact://URI、实际字节SHA256与长度；不能把另一job、固定MD或其它版本文件替换成增量输入。
- E12/verify_repair_chain_241250097.py可对B08已下载证据离线核验；输出明确列出已核验9项和未下载项。它不证明未提供的服务端源码/镜像来源，也不替代E11-B独立验收。
