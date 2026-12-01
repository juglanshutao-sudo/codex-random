# 有序层实验台

把同一段键值操作写进两个本地目录，观察合并阈值怎样改变文件大小和查询次数。面向正在学习 LSM（日志结构合并树）的数据库开发者。每次写入有递增序号，磁盘表可以直接当 JSONL 阅读。

## 从一条删除记录开始

需要 Linux、本地支持文件与目录 fsync 和 flock 的文件系统、Python 3.11+。只用 Python 标准库（PSF 许可证），无需下载数据或安装包。源码和示例为本项目编写，外部资料只作引用。发行许可遵循所在仓库的授权。

在本项目目录执行以下命令。示例将生成两张有序表，查询已删的 alpha 返回 null，半开区间 [beta, theta) 返回 beta=new 和 omega=v2。

```sh
demo=$(mktemp -d)
python -B strata.py "$demo/db" --flush-keys 8 --fan-in 6 replay sample.jsonl
cat "$demo/db"/table-*.jsonl
python -B strata.py "$demo/db" scan
python -B strata.py "$demo/db" put alpha restored
python -B strata.py "$demo/db" get alpha
python -B strata.py "$demo/db" flush
python -B strata.py "$demo/db" compact
python -B strata.py "$demo/db" inspect
```

样例的第一张表仍有旧值 alpha=old，第二张表的 `["alpha",3,null]` 遮住它。打开新进程即可检验恢复。再次 put 会获得新序号，恢复可见键可采用这种补写方式。合并会永久清除失效版本，实验前可关闭所有进程并复制整个目录以保存快照。已生成的原始文件与事件在 [磁盘样本](evidence/example.db/) 和 [输出](evidence/sample-output.json)。

## 操作与存储协议

JSONL 每行输入一个操作。put 的 key、value 与 delete/get 的 key 均为合法 Unicode 字符串，允许空串。scan 的 start、end 各自可省略，按 Unicode 码点排序，左闭右开。相同端点为空区间，反向区间报错。完整 trace 在执行第一步前检查语法和字段。已开始的回放逐项提交，中断后可以看到已落盘前缀，重放写操作会分配新序号。命令成功返回 JSON，错误写到 stderr，退出码 2。

| 入口 | 结果或作用 |
| --- | --- |
| put K V / delete K | 同步追加 WAL，返回新序号。删除不存在的键也写墓碑。 |
| get K / scan [--start A] [--end B] | 返回字符串或 null，以及排序后的键值对列表。 |
| flush | 将缓冲区内每个键的最新版本写入独立有序文件。关闭时允许保留 WAL，重启时重放。 |
| compact [--count N] | 仅合并磁盘上最新 N 张相邻表（缺省为全部，N 需为正，超过现有表数则取全部）。要包括内存写入请先 flush。 |
| inspect | 返回序号、检查点、缓冲键数、配置，以及由新到旧排列的活动表与摘要。 |
| replay FILE | 返回每条结果、本次操作产生的 flush/compact 事件和本次打开期间的累计指标。 |

初建时设置 `--flush-keys`（至少 1，默认为 8 个不同键）和 `--fan-in`（至少 2，默认为 4）。再次打开时读取持久配置。表按键递增排序，记录为 [键, 序号, 值或 null]。点查先读内存，再依据表的最小、最大键裁剪，从新到旧寻找首个命中。扫描通过堆归并按键分组并选择最大序号。

每次 flush 后，如果最新 N 张表同级，自动合并并晋升一级，以后续同级组继续合并。手工合并同样只处理连续的最新表。输入覆盖所有磁盘老版本时可以清除墓碑，存在更老的表时保守保留。空结果不会生成空文件。每个进程在包括读取的整个会话期间持独占非阻塞文件锁，另一进程得到“already open”；Python Store 实例限单线程使用。

MANIFEST 带 SHA-256，记录活动表名、文件摘要、范围和检查点。表先写临时文件并 fsync，再 rename 并 fsync 目录，之后用同样顺序替换清单，最后才截断 WAL 或回收旧表。WAL 每行有校验和，写入逐条 fsync。重开时验证清单与活动表，仅重放检查点之后的连续记录，截断无换行的残尾并回收清单之外的表。完整坏记录或缺少活动文件会报错。进程在写入同步后、返回前终止，该写可能已可见。没有跨操作事务、并行读快照或介质故障修复。

## 可复现实验

```sh
python -B v0.py
python -B -m unittest -v test_strata
python -B compare.py
python -B compare.py --seed 221 --fan-in 2 6 --write-trace "$demo/trace.jsonl"
```

固定 150 次写删、150 次点查和 15 次扫描，种子 221，34 个键中前五个写入权重为其他键的八倍。逐个查询与独立字典模型核对，关库后再次验证最终扫描。相同的 165 个答案产生相同 SHA-256。两组均写入 2,840 字节初始有序表；fan-in 2 合并另写 7,386 字节，点查探测 230 张表。fan-in 6 合并另写 1,506 字节，点查探测 324 张表。[完整计数](evidence/comparison.json)

payload_bytes 仅累计写删键和值的 UTF-8 长度。wal_bytes 包含实际帧、校验和及换行。flush_bytes / merge_bytes 是写入对应表的真实文件字节数。lookup_probes / scan_probes 只数范围裁剪后打开的表；records_read 只数用户查询解码的表记录，包含堆前瞻。wal_recovered、torn_tail_bytes 记录本次打开的重放记录数和截断残尾字节数。所有指标按打开会话清零，文件系统元数据、启动时校验读取、操作系统缓存、块对齐与耗时不计。示例解释该逻辑工作负载，不能预测设备延迟。

## 调研与取舍

实际学习问题是读懂“删除为什么还占文件空间”及“合并次数为何改变读成本”。体验走查从逐行读表开始，经删除后半合并、全合并与重开，最终比较成本。需求依据为公开资料所记录的机制与应用场景，尚无真实教学用户试用数据。

- LevelDB 的实现说明讲解 journal、memtable、不可变表与 manifest，且规定删除标记与更深层重叠数据的关系。实验台用可读 JSONL 和确定性的连续表归并暴露每一步，支持手工制造保留墓碑的反例。[LevelDB 实现说明](https://github.com/google/leveldb/blob/main/doc/impl.md)
- RocksDB 把合并策略与参与归并和读取的表集合联系起来。这里固定采用同级 fan-in，保留运行级计数以便改变单个参数。生产系统具备后台调度及更丰富的合并策略。[RocksDB Compaction](https://github.com/meta/rocksdb/wiki/Compaction)
- Bigtable 的论文列举网页索引、地图与金融服务等资料访问模式。此处选用本机合成热点轨迹以保证可重复性；实验没有实现分布式分片或复制。[Chang 等，Bigtable](https://research.google/pubs/bigtable-a-distributed-storage-system-for-structured-data/)

## 验收与边界

[阶段记录](STAGES.md) 关联可运行的反例和原始输出。测试以独立字典检查三种阈值、空串和 Unicode 键、删除后重插、部分与全部合并、半开边界；另在真实子进程进行七处强制终止并重开。损坏校验、撕裂残尾、并发打开和错误输入分别覆盖。进程退出测试无法证明物理断电时设备兑现 fsync 的行为。表查询顺序读取，内存容纳当前 memtable 与扫码结果；一次归并的表数受本机文件描述符限额约束。
