# 需求与参考核查

2026-12-03 通过公开原文核查，代码与示例均为本项目独立编写，无外部运行时依赖或导入素材。

| 来源 | 实际核查与参考能力 | 本项目取舍和差距 |
|---|---|---|
| Pedro Celis，Waterloo 技术报告 CS-86-14《Robin Hood Hashing》，1986 | 阅读第 2 章的驻留规则及相等时的取舍，第 7 章的结论；以探测长度的分布解释重新排序。原文未标示本项目可用的重分发授权，只引用链接。 | 此处使用相邻环形线性探测与任意整数家槽，保留先到者。论文随机探测分析中的理论数值不能直接套用本负载。 [Waterloo 原文](https://cs.uwaterloo.ca/research/tr/1986/CS-86-14.pdf) |
| Emmanuel Goossaert，《Robin Hood hashing: backward shift deletion》，2013-11-17 | 阅读作者对此前删除测量的说明、停止条件及图 1，核查其按均值、p95、方差观察 DIB 的实验口径。文章与插图版权由作者持有，未复制。 | 这里把 DIB 规则变成具体的删、移、停事件，采用正好相同的普通线性探测工作负载；此处读槽计数也包含终止探测，与文中 DIB 口径有区别。 [作者原文](https://codecapsule.com/2013/11/17/robin-hood-hashing-backward-shift-deletion/) |
| Tessil，《robin-map》，README 与 v1.4.0 的 robin_hash.h，MIT | 阅读 README 的增长策略与序列化示例，核对代码 find_impl、erase_from_bucket、insert_value_impl 的比较方向和搬动条件。 | 该实现包含扩缩容、持久化接口与类型泛化。本项目固定容量、记录每一次读写、以经过校验的双布局回放，未构建 C++ 性能对标，也未复用其源码。 [项目与许可](https://github.com/Tessil/robin-map) · [核查版本](https://github.com/Tessil/robin-map/blob/v1.4.0/include/tsl/robin_hash.h) |

**公开观察。** Goossaert 在 2013-11-17 记录了早期实现出现删除后表现较差的情况，以及改用后移后重新测量的结果；Tessil 公开的实现区分了查找停止与删除停止。**使用场景推断。** 正在学习实现的人可能需要把一次异常查找反推到具体的环形搬动。此处用自编五槽案例表达该场景。没有做用户访谈或观察真人操作。[Goossaert](https://codecapsule.com/2013/11/17/robin-hood-hashing-backward-shift-deletion/) · [Tessil](https://github.com/Tessil/robin-map/blob/v1.4.0/include/tsl/robin_hash.h)

## 独立实现对照

批次独立系统评审在 V1 归档上编译了 MIT 许可的 Tessil v1.4.0，并给其 C++ 容器加上相同的满表拒绝语义。评审记录的 4,000 次返回状态与旧值全部一致。该检查比较外部可见的操作语义。评审给出的两槽伪造与五槽热点反例现均可由随版本提供的命令复现。V3 把每次读写和可调写价纳入比较，数值来自本项目的两种固定容量实现。Tessil 的扩容、元数据和内存成本保留在其自身的实现范围内。[独立评审的环境、样本及结果](../_lab/batches/20261202-3a62e0c216f4/reviews/systems/P16.md) · [Tessil 核查版本](https://github.com/Tessil/robin-map/tree/v1.4.0)
