# ADR 076：以真实管线和隔离 API 验证失败

日期：2026-12-01。成员：叶原原（241250076）。

E11 需要辨认实际配置拒绝发生在哪个阶段，并证明已有证据保持完整；E12 需要以 HTTP 查询确认已受理任务的失败终态。

E11 采用独立受控 Git 样例和不同 OUT，直接执行正常 `-O1` 与异常 `-O2` 管线。E12 在容器 loopback 上用全新 Store 和缺少 `config.h` 的目标提交触发 profile 校验失败。两个专项走现有接口，不需要改动共享服务。

输入为 `mode/repo/base/target`，API 额外传入 `idempotency_key`。E11 核对 `status/error`、退出码和旧证据哈希；E12 核对 HTTP 状态码、`job_id/trace_id/status/error` 与产物记录。网络隔离下验证即可重复执行。
