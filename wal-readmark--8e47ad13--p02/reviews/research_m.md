# P02 方法与实现独立审查

评审任务 `/root/research_m`，作者 `/root/p02`。对象为 `af39ec0815d23bf5b276a215a6c16be5614cffe7` 的 wal-readmark。Linux 6.18.64 x86_64，CPython 3.12.14，SQLite 3.53.1，本机临时文件系统。`evidence/default.json` 的 SHA-256 为 `21549811573ce28f8e94cdbfb0665490cb6d3ee53e579f94f702c7e499a26e43`。

## 检查与原始结果

在项目目录运行以下命令。

```sh
bash verify.sh
mkdir -p /tmp/research_m_wal
python3 wal_readmark.py run --temp-parent /tmp/research_m_wal > /tmp/research_m_wal/default.json
python3 wal_readmark.py report /tmp/research_m_wal/default.json
```

5 项测试通过，V0 的 JSON 与留档相同。将两份默认数据的每个 `stages`、`marks`、`settings`、`branch`、`repeat` 逐一比较，9 组全部一致。每轮在 129 个有效帧下，三个 PASSIVE 的累计回填帧分别为 `1,65,129`（先释放旧读者）、`1,1,129`（先释放新读者）、`129,129,129`（对照）。三次 PASSIVE 都保留 `531512 = 32 + 129 × (4096 + 24)` 字节。最后的 TRUNCATE 在所有组均得到 `(0,0,0)` 及零字节文件。留档共 1,161 个 COMMIT 计时。重跑第一轮的三个 p50 分别为 412.8、249.4、271.1 微秒。

额外验证保持释放次序不变，只去掉两读者间的写入。独立使用 `sqlite3.connect(..., isolation_level=None)` 创建三个连接，设 WAL、禁用自动检查点，在建表写入后 TRUNCATE，写至版本 1；A、B 先后 BEGIN 并 SELECT 读出 1；再 UPDATE 到版本 9。每组在均持有、释放一个、全部释放三个时间点执行 PASSIVE。按 A/B 与 B/A 两种次序得到相同的三元组序列 `[(0,9,1),(0,9,1),(0,9,9)]`。次序效应确实依赖读标记之间有新提交。

## 方法判定

发现文档在 V1 前已记录 H1–H3 与反驳条件。两种释放次序采用等长写入、独立数据库、同位置的观测操作。对照仍保持连接打开并在相同时间 SELECT，实质变化是长事务的持有与释放。代码在写结束后才操纵释放次序，数据不能估算释放处理对之前写入耗时的因果效应，作者也只报告描述性分位数。这一环境下 H1 分别 3/3、H2 为 9/9、H3 为 3/3。在声明范围内获得支持，M 通过；未发现需修正的问题。

## V2 与 V3 的影响范围复核

评审 `/root/research_m` 复核 `e155577` 的报告验证与 `1b8c98f` 的真实四模式实验。执行 `bash verify.sh`，6 项测试通过，V0 及四模式数据均与原始结果吻合。`report` 在计算假设之前验证预定阶段、有效帧计数、逐提交计数与分支覆盖。新增实验以每组全新临时库、同样的 4096 字节页与零 busy timeout 对照两种读标记，释放前后各调用一次该组指定的 SQLite checkpoint。

直接调用 `checkpoint_modes.study()` 得到以下持有时三元组，以 `(busy,有效帧,回填)` 记录。读者在最新版本且写入暂停时，PASSIVE 与 FULL 均为 `(0,1,1)`；RESTART 与 TRUNCATE 均为 `(1,1,1)`。读者之后再写一次时，PASSIVE 是 `(0,2,1)`，其余三者是 `(1,2,1)`。释放后所有 busy 为零，前三模式完全回填且保留物理文件，TRUNCATE 是 `(0,0,0)` 且物理文件降为 0 字节。重复实测支持零等待、单写者和固定时间线上的模式差异。各模式所见结果应在该观测时刻解释；全部回填和可重启是两个独立判断。影响范围复验通过。
