# B08 回传 C1 签收（2026-12-05）

结论：C1 双向项目交叉测试及 A 当次报告交接证据已离线核验签收，不代表 E13 整体门禁通过。

原始包 `B08-E13-E14-回传A08-20261205.zip` 保存在仓库外 `Lab/lab13-14/`，不修改。包内 1,866 项文件清单及 1,618 项任务产物的 SHA-256、长度核验通过，无缺件或哈希不符。本机详细校验索引位于同目录的 `B08回传_本地核验.json`。

B08 运行器：`53681fa76800f51fc954db576f1b2be404085b89`。

## A 当次报告在 B 侧消费

`work/C1-A08-report/fixed-md-input.json` 的来源 job、trace、报告 SHA 与已归档 A08 增量报告的原始字节一致：

- 来源 job：`job-574a218e4def42ea90c985769fba6910`
- 来源 trace：`trace-cd5fdc6b669b4e65ab6e7b5854464e9d`
- 报告 SHA：`cc976f6277c7cb71f541fa010ed411a504fb65e638af48c41098c4a392e73aaa`
- B08 目标：`52b06d05df7a2bc8df13bb82e74714e99e1022e4`
- B 侧 job：`job-a40a46cc774641c4a767b7abcb1587a4`
- B 侧 trace：`trace-74a1915185e8471f9407d302e9978ba1`

B 侧结果 SUCCEEDED，validation.accepted=true，recheck 为 SUCCEEDED 且无 MISSING。

## B08 独立验证 A08 v2

- A08 目标：`25f4fef9b8038d79c1df235af9443f7d3246ac37`
- job：`job-459f4cac88b9467eb530071bbc52e6ce`
- trace：`trace-d70b629f053e41d7a15605da82ce5694`

五阶段成功，补丁接受，复检无 MISSING。以上由 B08 执行，A08 离线核验，不记为 A08 本人在 B08 环境重新运行。

## 后续边界

C2–C8、H1–H3 的 B08 证据待本组对应负责人专项签收；本组实际完成度、阻断缺陷及完整门禁另行汇总。包内 E14 结果为 B08 部署结果，不直接替代 A08 部署验收。候选仍待双方确认仓库、提交及负责人，不创建标签。

B08 文档引用 A08 旧提交的四服务失败；后续 `203b3d8` 的[成功 CI](https://github.com/LoShell/DevOps-Course-Assignment-A08/actions/runs/47314815535)单独保留，不重写旧证据。

本签收为仓库记录，群聊或其他对外签收消息由用户自行发送。
