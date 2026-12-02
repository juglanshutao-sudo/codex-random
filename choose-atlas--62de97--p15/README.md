# Choose Atlas · 组合分片册

将 k 个严格递增的位置和一个从零开始的字典序序号相互转换。算法实验者可给多个工作进程分配互不重叠的连续片段；需要从中间接续时，数据库保留了已经输出的组合和下一个序号。位置对应用户自己保存的有序母集。更改母集顺序会改变位置的含义。

需要 Python 3.10+ 和标准库 sqlite3。以下为 Linux 本地文件系统中的命令。所有演示数据和代码为本项目原创。

```sh
python atlas.py count 8 3
python atlas.py unrank 8 3 41
python atlas.py rank 8 3 2 4 6
python atlas.py shard 9 3 7 4
python atlas.py init 9 3 7 4 work.sqlite
python atlas.py step work.sqlite 5
python atlas.py status work.sqlite
python atlas.py step work.sqlite 99
python atlas.py export work.sqlite > part-4.jsonl
```

`init n k parts part db` 选择编号为 part 的分片（0 ≤ part < parts）。文件必须尚不存在，每个分片建一个数据库。上述工作从序号 48 开始，第一批结束时下次应处理 53，再次打开后写完直至 60（排他）。export 输出当前已提交行；status 的 complete 标志说明是否已走完整个分片。不要在 shell 中把重定向输出指定为现有数据库。改变分片数量会改变边界，应另起一套任务。序号在 JSON 中保存成十进制字符串，防止 IEEE 754 消费方损失精度。导出位置为整数，特别大的母集在下游也需要精确整数解析器。

## 顺序和机制

例如 n=4、k=2 的顺序为 01、02、03、12、13、23。k=0 恰好有一个空组合；所有十进制序号范围均为 [0,C(n,k))。当剩余元素个数为 r，起始候选为 a，跳到 x 前需要跨过 C(n−a,r)−C(n−x,r) 个组合。累加该式得到 rank；unrank 在每个位置用整数二分定位包含目标序号的前缀。整个查找只访问 O(k log(n+1)) 次二项式值，实际计算成本依赖 n、k 和整数位宽。连续枚举只需在页首解一次序号，后续按字典序原地推进。结果个数按商余分片，前余数个分片各多一项，允许空片。

持久化使用 SQLite 单事务写入组合和下一个序号。多个进程针对同一工作文件 step 时串行获取写锁；批次插入失败，整批和游标一起回滚。各分片可以在不同文件中并行。数据库大小随已落盘行数增长。该实现依赖普通本地文件系统的硬链接和 SQLite 锁语义，未对网络文件系统作持久性验证。单文件不宜存储超过 SQLite 行数/文件大小上限的结果；随机定位不要求先持久化整个前缀。

## 对照、证据和边界

批次 20261201-62de97 / P15，负责人 /root/p15。立项重点是明确字典序、在巨大序号处直接定位、确保分页/进程重启后无重复无遗漏。三个参照于本批通过仓库文档或源码查阅。

- CPython 的 itertools.combinations 按输入位置顺序产生组合。这里直接用它的输出作为独立顺序真值；本工具额外支持按序号随机访问。[CPython itertools](https://github.com/python/cpython/blob/HEAD/Doc/library/itertools.rst)
- SymPy 的 Subset 将不同排名约定显式区分。本项目将固定 k 的零基字典序写入持久化状态，拒绝未知排序版本。没有实现可变基数的幂集。[SymPy](https://github.com/sympy/sympy/blob/HEAD/sympy/combinatorics/subsets.py)
- more-itertools 的 nth_combination 配方演示直接定位一项。这里以整数二分跳过前缀，增加双向映射及原子续跑；未进行跨库基准测试。[more-itertools](https://github.com/more-itertools/more-itertools/blob/HEAD/more_itertools/recipes.py)

V0 在 56 个组合上核对二项式跳块与枚举的逐项一致性。[原始记录](evidence/v0.txt)

V1 实现排名、反排名、均衡分片、数据库初始化与事务分页、进度读取和 JSONL 输出。实测 n=0..11 的全部 k 和组合，含边界；一次人为中断插入回滚了前面的行，并验证四个并发写者得到连续唯一区间。九元素示例通过独立 CLI 进程重开；n=10⁹、k=32 时验证 253 位中间序号的往返。具体机器的单次耗时用于复核，不能推断任意整数规模的速度。[测试](evidence/tests.txt) · [CLI 与大整数演示](evidence/demo.txt)

```sh
python -B -m unittest -v
python -B demo.py
```

## 多人交付与跨片核查

V2 在新建数据库中记录分片编号、总片数及有序母集身份。未传标签时，母集定义为整数位置 0 到 n−1；如标签有实际含义，创建每个分片时传同一份 `--universe labels.json`。文件应是 n 个互异字符串组成的有序 JSON 数组。身份取规范化 JSON 字节的 SHA-256，重排标签会导致不匹配；程序不会改写字符串的 Unicode 表示。旧版工作文件仍可续跑和导出，也可以整套核对实际序号覆盖。其数据库缺少分片编号及外部标签身份，出现重合的空片时无法确定归属，会明确报错。

V3 可在验收过程中将多片结果按序号流式拼接到**新** JSONL。输入文件可任意排序。核查会拒绝遗漏、重复、排序语义或划分参数不一致、未完成与损坏的数据。除区间连续性外，还逐行检查序号和位置组合的实际排名。每次只保持一片的只读事务，按行写到目标同目录的临时文件；所有检查通过后才安装结果。给出 `--part-range FIRST STOP` 可直接核验、导出半开分片编号区间，之前各片无需到场。完整验收包括零长度分片。检查成本随提供的实际行数及每次排名的成本增长。

以下示例从多个工作进程收回以 `p0.sqlite` 等命名的文件。可用最后一条命令自动创建完整样本、复演和比对。

```sh
python atlas.py verify p*.sqlite --universe labels.json
python atlas.py gather tail.jsonl p4.sqlite p5.sqlite p6.sqlite --part-range 4 7
python -B verify_delivery.py
python -B -m unittest -v
```

实测 9 选 3 的 7 片，共收到 84 行，漏交末片时诊断给出片号 6。仅提供第 4 至 6 片时得到序号 48–83 的 36 行，结果逐行与 itertools 枚举相符。测试还向最后一行注入合法但排名错误的组合，确认报告出错且目标文件不存在。[完整交付演示](evidence/combined-demo.txt) · [九项测试](evidence/tests-v3.txt)

## 最终验收

V3 代码版本 `0fee5772764a` 已完成独立复验。七片合计 84 行与独立枚举一致，可核验断点、缺片、重片和有序母集身份。 [初审、修正与复验记录](reviews/README.md) · [项目元数据](project.json)
