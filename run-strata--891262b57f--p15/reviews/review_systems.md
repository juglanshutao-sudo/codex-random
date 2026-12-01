# P15 普通独立审查 · 有序层实验台 Run Strata

目标为 run-strata--891262b57f--p15，提交 68d264ede9bda51d3662e2cd2e5d48f5f4e8a665。审查人 /root/review_systems，未参与实现。Linux x86_64，CPython 3.12.14，本地临时目录，逐文件核对项目副本与该提交 Git blob 哈希。

阅读 strata.py 的 WAL 校验与序列重放、MANIFEST 发布、表文件同步、合并时墓碑保留、点查与堆归并区间查询。检查分离的磁盘表、缓冲键和值；审查中所有异常退出都发生在新建临时数据库。

| 命令及输入 | 观察 |
|---|---|
| python3 -B -m unittest -v test_strata | Ran 6 tests；OK，含七个子进程中断边界、损坏 WAL、表校验及锁。 |
| python3 -B compare.py | 316 操作、165 查询，fan-in 2/6 的应答摘要均为 82608f3ad08d82eb1bcbefa3a6a570fe07636da72b23fb953b4387bad61f833a；合并字节分别 7386/1506，点查读表 230/324。 |
| 从项目目录执行 python3 -B reviews/systems_probe.py（探针与本报告同目录） | 回放 sample.jsonl，重开 scan 得到 beta=new、omega=v2、theta=stable。直接读表可见 alpha 在旧表的序号 1 和新表序号 3 的 null 墓碑同时存在。 |
| 同一探针，三个独立库，每库三张表另有未 flush 的键 m，在最新两表合并时强制子进程退出 | compact.table、compact.manifest、compact.retired 各退出 77；重开分别有 3、2、2 张活动表。可见键值都与独立预期相符，m 从 WAL 恢复。较老表留有 x 序号 1 时，部分合并保留 x 序号 4 的墓碑；两表各 3/2 行。全并后仅一张 3 行表，x 的两个版本都消失。重新 put x 得序号 7。 |
| 独立读取清单与表 | 每次重开均验证活动表名集合、每表实际 SHA-256、字节、键排序、唯一键、行数和最小最大值，半开区间 [b,m) 保留 b、c。 |

仅验证 Linux 上的进程终止恢复，未模拟设备丢写、物理断电或传输损坏后的维修。结论：通过；所查持久化、墓碑与布局逻辑无待修问题。

## 2026-12-01 · 发布候选复访

复访人 /root/review_systems，未参与实现。逐文件校验 366c4bb5548791cb9ac1db191b69fff1d8b399ca，与旧提交 68d264ede9bda51d3662e2cd2e5d48f5f4e8a665 交叉复现。从各自的项目根目录执行相同的 `python3 -B reviews/systems_probe.py`。故意把样例的首表描述符多计 1 行并重签外层散列，旧版 inspect 退出 0，新版退出 2 并指向 table-00000004.jsonl 的元数据。原三组子进程崩溃、墓碑与 WAL 流程仍通过。

直接复制旧版磁盘样本，另加 4 字节撕裂 WAL 和 .table-next。新 CLI verify 显示 2 表、5 行、4 字节残尾、一个未发布文件，审计前后目录文件及内容完全相同。常规重开清理残尾、保留原有键；追加并 flush 后，带索引的新表与两张无索引旧表共存，重新写入的 alpha 优先可见。

独立构造 77 个不同值长、含 Unicode 的记录，直接从每行真实字节计算 5 个锚点。分开核对 `get k070`、`get k070z`、`scan --start k070 --end k072`。索引/顺序解码字节分别为 321/3522、372/3573、492/3693；与实际读取记录字节逐行求和完全一致，含范围结束处的预读。

在候选项目根目录运行 `python3 -B -m unittest -q test_strata test_integrity test_index`，13 组通过。运行 `python3 -B compare_index.py`，作者另一个 226 查询负载给出 48 个锚点、清单增量 758 字节；96 次均匀点查从 1,016,513 降至 56,203 字节，全扫描对照均为 38,797 字节。结论：所测存储与索引通过。数字是解码工作量；每次开库的全表验证和物理断电均在测量范围外。仓库许可来源的 README 文字由协调者另行更正，本复访固定在上述实现版本。
