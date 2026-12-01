# P03 文献与问题初审

2026-12-01 18:59 UTC，独立评审 /root/science_l（L），冻结 f4e14a016ab96840a69aba8ae1e8f4d7c2630d70。git archive 提取 run-heat--f032a235--p03 至 /tmp/f032-L/P03。Linux x86_64、CPython 3.12.14。

O’Neil 等的 LSM-tree 原文描述将内存积累的条目批次合并至磁盘以及寻道成本。RocksDB 官方说明文档与源码枚举支持相邻层重叠文件、最小重叠字节比例及键空间循环选择。Monkey 第 4.1 节对零结果点查和 Bloom 假阳性推导预期 I/O。协议对无 Bloom 的文件探测、有序文件的分层、固定字节、数据与墓碑等简化均作了限定，研究指标与生产 I/O 的差别清楚。[LSM-tree](https://www.cs.umb.edu/~poneil/lsmtree.pdf) · [RocksDB 选文件](https://github.com/meta/rocksdb/wiki/Choose-Level-Compaction-Files) · [RocksDB 枚举](https://raw.githubusercontent.com/facebook/rocksdb/main/include/rocksdb/advanced_options.h) · [Monkey](https://nivdayan.github.io/monkeykeyvaluestore.pdf)

独立运行 python -，用 csv.DictReader 从 results/grid.csv 以 (family,seed) 分组，以 100×mean(after/before−1) 对 WA 与负查 p95 分别复算。实际有 240 行、60 组，每组 4 策略的 trace_sha256 均相同。heat 对 overlap 的 WA、负查 p95 配对变化为 monotone (0%,0%)、uniform (+11.583539%,−2.142857%)、drift (+3.707449%,−42.976190%)。uniform 的 WA 在 20/20 种子都升高，drift 的 WA 在 19/20 升高，drift 负查 p95 在 20/20 下降。按文中冻结的 6 项条件，2 项失败，联合假设被反驳。相同回放和固定成本支持比较。种子级读数是策略比较的重复单位，热度和布局规则的不同贡献需单独考察。

**L1（消融解释，可量化）。** README.md 开头已给热点族的 cold、heat 平均 p95；以相同种子逐对比较，heat 相对 cold 的热点负查 p95 平均增加 12.083333%，8 例更差、11 平、1 例更好。均匀族 heat 对 cold 的 WA 下降 6.164781%，负查 p95 增加 5.833333%。建议对 cold 明确给出配对方向及比较单位；仅凭 heat 相对 overlap 的 42.98% 无法把探测减少归因于热度。复验应由原种子级 CSV 重建各策略的配对值并标注为次要消融。原文已报告 cold 优于 heat 的热点均值，本项是解释加深，没有改变主要结论。

主张限定在三个生成器、定宽模型、无过滤器、平均种子级最近秩 p95；未验证生产延迟或磁盘物理写入。精确条件、统一清尾和未达门槛的样本足以在所声明范围内反驳实验假设。
