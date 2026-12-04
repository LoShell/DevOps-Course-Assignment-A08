# E12 隔离 API 失败任务查询

> 最终状态：实验与个人贡献已合入main（PR #34）；下文SHA、日志、计时、CI及未完成项描述保留当轮历史。后续共同收尾见 [统一状态](../../E12/STATUS.md)。

负责人：叶原原（241250076）。

将合法 E12 请求提交给全新 Store，由真实 worker 校验缺少 `config.h` 的目标快照。HTTP 202 证明服务受理，HTTP 200 的状态查询返回任务终态 `FAILED`，错误码为 `UNSUPPORTED_PROJECT`。再查产物清单，job、trace 和错误匹配状态响应。所有服务请求发往同一容器的 loopback，测试进程退出时清理本次服务。详见 [E12 个人记录](../records/241250076.md) 与原包中 `*-request.json`、`*-http.json`、`*-response.json` 和 `server.log`。
