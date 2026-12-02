# ADR-097-01：在报告消费边界绑定内外层版本

日期：2026-12-01；作者：邱莉扉241250097（Codex协助实现与执行）。状态：实现完成，待PR审阅。

问题：在2f01866真实E11报告基础上，把data.commit改为base并重新计算正确文件哈希，外层commit保持target，check_envelope仍接受。SHA256只能证明收到的字节与引用一致，不能证明内外层语义版本一致。

候选：仅依赖patch()后续STALE_REPORT保护；或在通用消费者入口统一验证。采用后者，在调用修复器前给出明确错误，并让fixed-md和incremental-check保持相同契约。保留patch原有保护。

决策：incremental-check/fixed-md的data必须是对象且含commit；内外层必须等于请求目标版本。full-check底层原始数据没有commit，兼容此结构；如果它显式带commit也必须一致。非对象envelope和缺版本data返回SCHEMA_MISMATCH，版本不符返回STALE_REPORT。修复器消费处按e11-b/e12显式指定fixed-md/incremental-check类型。

验证：修复前实际反例退出1；固定源码`fcd5ad47bb50379adfaab774b306bafe920fa7ab`后11案例全符合预期，完整19测试通过。current full-check兼容，外层旧版本/错误schema/错误kind/哈希变化仍拒绝。旧合法契约测试夹具补data.commit是修复测试输入，不删除或放宽断言。

E12决策：离线核验组长已有同job下载件，避免重复提交共同任务。仅将实际9份字节和原始HTTP元数据纳入已验证范围；其它manifest项、服务端运行源码与独立E11-B证据明确待提供。
