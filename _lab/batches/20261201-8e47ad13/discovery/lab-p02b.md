# P02 · SQLite 的 WAL 被哪一个读快照钉住？

候选名 wal-readmark-lab。受众是排查 SQLite 日志持续增长的应用工程师。拟用两个先后取得快照的读连接、一个写连接和相同事务的无读者对照，交替释放新旧读者。每个阶段保存两个读者的可见值、写入端最新值、已提交与已回填帧、积压帧、实际 WAL 字节、提交 p50/p99。该顺序用于检验哪个读者在阻挡回填，并区分检查点追平与释放磁盘空间。

## 研究参照

- SQLite WAL 指南解释读端保存 end mark、写入可继续追加、检查点有时需等待旧读者。用它指导“新连接打开了”与“读快照已经取得”的差别，实验在 BEGIN 后实际执行并读取 SELECT。[SQLite WAL 指南](https://sqlite.org/wal.html)
- sqlite3_wal_checkpoint_v2 参考定义 PASSIVE 的非等待语义、返回的日志帧及已累计回填帧、TRUNCATE 成功时两个计数为零。busy 字段为 0 仍可有积压。[SQLite 检查点接口](https://sqlite.org/c3ref/wal_checkpoint_v2.html)
- Litestream 在复制 SQLite WAL 时刻意持有读事务，避免在复制所需内容前发生 WAL 重置。它提供实际系统中的设计动机。实验只观测 SQLite 自身，不启动复制系统。[Litestream 工作原理](https://litestream.io/how-it-works/)

## 预注册与边界

H1：A、B 在不同提交点各自持有真实快照后，释放较新 B 对已回填帧的推进为 0；另起同样数据库，先放开较旧 A、仍持有 B，推进应大于 0 且仍有积压。任一不满足即推翻。H2：所有读者释放且写入暂停后，PASSIVE 应使积压为 0 但 WAL 仍占空间；紧接着 TRUNCATE 成功并将物理文件降为 0 字节。H3：相同读写计划下的无读者对照每次 PASSIVE 均清空积压。写入延迟仅作描述，按重复轮次保留 p50/p99，无硬件无关的胜负门槛。

难点是初始化后先 TRUNCATE，再写一条已提交的新版本以建立非零读标记，读端 BEGIN 后必须执行 SELECT；两条时间线独立数据库，控制 PASSIVE 本身的观测效应，物理文件大小与有效日志帧另列。限定本地临时文件、串行调度多连接、单行等长更新、关自动检查点、固定页大小与同步模式。结果不能估计生产设备 fsync 开销或承诺吞吐。

有限可行性探针用 Python 标准库原生 SQLite，对单读快照执行四次 UPDATE，得到 held=(0,5,1)、released=(0,5,5)、truncate=(0,0,0)，WAL 为 0 字节；正式的两个读者分支尚未运行。
