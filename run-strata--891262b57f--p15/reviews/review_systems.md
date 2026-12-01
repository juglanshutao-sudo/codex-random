# P15 普通独立审查 · 有序层实验台 Run Strata

目标为 run-strata--891262b57f--p15，提交 68d264ede9bda51d3662e2cd2e5d48f5f4e8a665。审查人 /root/review_systems，未参与实现。Linux x86_64，CPython 3.12.14，本地临时目录，逐文件核对项目副本与该提交 Git blob 哈希。

阅读 strata.py 的 WAL 校验与序列重放、MANIFEST 发布、表文件同步、合并时墓碑保留、点查与堆归并区间查询。检查分离的磁盘表、缓冲键和值；审查中所有异常退出都发生在新建临时数据库。

| 命令及输入 | 观察 |
|---|---|
| python3 -B -m unittest -v test_strata | Ran 6 tests；OK，含七个子进程中断边界、损坏 WAL、表校验及锁。 |
| python3 -B compare.py | 316 操作、165 查询，fan-in 2/6 的应答摘要均为 82608f3ad08d82eb1bcbefa3a6a570fe07636da72b23fb953b4387bad61f833a；合并字节分别 7386/1506，点查读表 230/324。 |
| 从项目目录执行 python3 -B /path/to/P15-probe.py（探针与本报告同目录） | 回放 sample.jsonl，重开 scan 得到 beta=new、omega=v2、theta=stable。直接读表可见 alpha 在旧表的序号 1 和新表序号 3 的 null 墓碑同时存在。 |
| 同一探针，三个独立库，每库三张表另有未 flush 的键 m，在最新两表合并时强制子进程退出 | compact.table、compact.manifest、compact.retired 各退出 77；重开分别有 3、2、2 张活动表。可见键值都与独立预期相符，m 从 WAL 恢复。较老表留有 x 序号 1 时，部分合并保留 x 序号 4 的墓碑；两表各 3/2 行。全并后仅一张 3 行表，x 的两个版本都消失。重新 put x 得序号 7。 |
| 独立读取清单与表 | 每次重开均验证活动表名集合、每表实际 SHA-256、字节、键排序、唯一键、行数和最小最大值，半开区间 [b,m) 保留 b、c。 |

仅验证 Linux 上的进程终止恢复，未模拟设备丢写、物理断电或传输损坏后的维修。结论：通过；所查持久化、墓碑与布局逻辑无待修问题。
