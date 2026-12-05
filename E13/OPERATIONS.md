# A08 E13 操作手册

适用：Linux 云机上的现有 E11/E12 仓库。本文记录 088 已实测的准备与正常检测；其他专项按分工继续执行。详细故障矩阵和教师项目命令以[课程 E13 手册](../course-support/e13e14/manuals/01_E13交叉测试与门禁.md)及[三个项目指南](../course-support/e13e14/manuals/03_E13三个项目运行指南.md)为准。不要把 088 学号、旧输出目录直接用于其他成员的新运行。

## 已知输入与版本

|材料|版本/用途|
|---|---|
|工具实验版本|e9fb4ba022c59f17b31fc97cd2a927b52ce0e509|
|088 镜像|course-e11e12:241250088；ID 见个人记录|
|A08 项目 base|8ab144677d9416a8ea5394efb5722d80dcb2d4df|
|A08 项目最终 target|25f4fef9b8038d79c1df235af9443f7d3246ac37|
|B08 项目 base|888ae295c70b4475c28611ffabf6a516f0e519b4|
|B08 项目 target|52b06d05df7a2bc8df13bb82e74714e99e1022e4|

A08 旧 v1 项目包作废。最终 v2 在新目录恢复后再次跑通五阶段、产物哈希及日志扫描。项目是课程双 C 样例经个人改动演进，不称为外部生产项目。无需重建已验证项目，接收最终 bundle 即可保留历史。

## 1. 基线与身份

在本人仓库检查 git status --short、git rev-parse HEAD、git config --local user.name 和 docker image inspect。确保实际输入与记录版本一致。执行：

```bash
python3 run_e11e12.py test
```

088 实测 25 项通过。固定样例原候选因 Debian 默认源下载慢在 DRAFT 第二轮达到 600 秒，保留 FAILED/TIMED_OUT 原件。复制候选并更换软件源、生成新请求，保持原 target、固定基础镜像 digest 和 600 秒时限后成功；不将此基础设施故障作为 C4 受控测试通过证据。

## 2. 接收和恢复项目

用 SFTP 上传对方包到本人目录，先核对外层 SHA，再在解压目录执行 sha256sum -c SHA256SUMS.txt。包内容只解压到全新目录，先检查归档路径，不覆盖已有项目。

A08 v2 包内 project.bundle 可 git clone 到 data/e13-a08-project/repo；candidate.Dockerfile 和请求放在 data/e13-a08-project 下。已有该目录应保留，使用新路径时只调整请求 repo/candidate 的 /course 挂载前缀。B08 包包含裸仓库 tar.gz，先解压再 clone --no-hardlinks。

B08 解压副本曾保留其他 UID，Git 报 dubious ownership。核对目标为本人 data 下新解压的 b08-e13-project.git 后，仅将该副本 chown 到当前 UID/GID 再 clone；不要给整个共享目录改属主或设置 safe.directory=*。原始包保留用于哈希核验。

## 3. DRAFT 输入预检

A 侧个人检测项目未必包含完整 DRAFT 输入。项目必须带 Dockerfile.broken，不能仅交付外部候选。当前教学 prepare_candidate 要求故障文件第一行是 FROM 标签，候选使用同标签附 digest，且保留原 COPY/构建/CMD 指令，修复通过新增 RUN 指令实现。故障应能复现 missing make，网络等基础设施失败不算故障复现。

当前 v2 已满足要求，无需再修改。其他新项目先执行 prepare_candidate 预检再运行。该格式属于当前教学实现，不是通用 Dockerfile 规则。

## 4. 每轮运行

先把 REQUEST 设置为实际存在的项目请求，例如 A 侧测试 B08 用 data/e13-b08-project/e11-a.json，本组完整回归用已恢复 v2 的 e12.json。确认新请求目标和候选路径正确后执行：

```bash
# 在本人仓库根目录，先设置 REQUEST，再整块运行
(
set -eu
: "${REQUEST:?先设置实际请求文件}"
test -f "$REQUEST"
mkdir -p work
RUN=$(mktemp -d work/e13-run-XXXXXXXX)
git rev-parse HEAD > "$RUN/source-sha.txt"
git status --short > "$RUN/source-status.txt"
cp "$REQUEST" "$RUN/request.json"
SID=$(git config --local user.name)
docker image inspect "course-e11e12:$SID" --format '{{.Id}}' > "$RUN/image-id.txt"
set +e
python3 run_e11e12.py run --request "$REQUEST" --out "$RUN/evidence" > "$RUN/console.log" 2>&1
CODE=$?
set -e
printf '%s\n' "$CODE" > "$RUN/exit-code.txt"
echo "EXIT=$CODE EVIDENCE=$RUN"
)
```

首次使用须 mkdir -p work。失败立即保存目录，查看 result.json 和内层结果、build-stderr.log；修复后使用新目录，不覆盖原件。A 侧 e11-a 只有 full-check/incremental-check，不要求出现五阶段；完整 e12 才要求 draft/full-check/incremental-check/repair/recheck。

## 5. 核验与回传

成功需要同时核对退出码、result.status、完整 target、各报告 job_id/trace_id/commit。清单 URI 必须属于本 job，解析路径不能越过结果目录，逐项比较实际字节 SHA-256 和长度。完整 e12 额外核对修复消费本轮增量报告、补丁 accepted、最终 recheck 无 MISSING。执行 scan_runtime_logs.py 检查本轮目录，只有退出 0 且 errors=0 才记日志扫描完成。

保留整个原始结果目录、请求、候选、控制台、退出码、工具 SHA、镜像 ID、平台架构和交接摘要。A 侧结果报告交 B08，核对对方实际消费的来源 job/trace/报告 SHA，最后验收其修复与复检。不要用旧 fixed-md 或教师样例替代本轮报告。

## 6. 088 已执行索引与后续

所有实际路径、任务号及归档哈希见[个人记录](records/241250088.md)和[校验索引](validation/241250088-checkpoint.json)。服务器检查点 E13-088-checkpoint-DIqjNLg3 已通过本机 13 项校验，四轮成功任务产物已离线复核。原始包不提交 Git。

C1 已签收；C2–C8 与 H1–H3 原始证据已核验，成员 PR 已合并，E13 门禁通过。088 的 A08 E14 正式四服务运行、故障恢复和归档也已完成；候选仍待发布。按[统一状态](STATUS.md)及[分工](CONTRIBUTIONS.md)推进后续个人复核与发布确认。
