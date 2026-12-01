# 研究协议（V0 前固定）

问题是：在完全相同的点查轨迹上，周期性完整词条能换到多少磁盘字节与解码工作？选择线性序列和稀疏偏移目录。一个重启组以完整词条开头，其余各条相对前一条存公共前缀长度和后缀。所有报告包含完整文件头、目录与校验。固定 k=1、4、16、64，同时运行不压缩的等间距目录，以及每条完整词都可二分定位的 k=1 基线。

- H1：4096 个分层对象名，k=16 的差分文件比同 k 的完整词文件小至少 40%。
- H2：在相同的均匀混合命中/落空轨迹上，k 从 4 增至 64 后，差分格式每查平均还原字节至少翻倍；目录二分中读取的整词也纳入还原总量。
- H3：由 256 个不同单字节词构成的零公共前缀语料，在 k=16 时差分文件严格大于完整词文件。
- 任一查询与逐词表建立的词→序号预言机结果不一致即属实现失败，停止解释统计结果。区分文件长、逻辑取数、还原完整词长；这里测的不是磁盘读请求、缓存缺页或运行延迟。

**参照，均查阅于 2026-12-01。**

1. LevelDB BlockBuilder 的格式注释、Add 和 Finish：独立重启条目、尾部偏移表、变长字段。本实验需无值词典和小到可以逐字节核查的固定宽字段。[构建器源码](https://raw.githubusercontent.com/google/leveldb/main/table/block_builder.cc)
2. LevelDB Block 迭代器 Seek 与 DecodeEntry 展示如何结合二分和顺序还原，以及在读取前检查长度。本实验用无状态点查隔离历史迭代位置影响；与 LevelDB SSTable 不互通。[读取器源码](https://raw.githubusercontent.com/google/leveldb/main/table/block.cc)
3. Manning 等《信息检索导论》5.2 的词典分块示例解释块首二分、块内线性寻找与指针摊销。对照同时固定块大小，防止把减少指针的收益算成共享前缀收益。[教材第 5 章](https://nlp.stanford.edu/IR-book/pdf/05comp.pdf)
4. Brisaboa 等对比多种压缩词典与查找方式。这里只检验最简单的相邻差分，结果不外推到语法压缩或完整搜索引擎。[Practical compressed string dictionaries](https://www.sciencedirect.com/science/article/pii/S0306437915001672)
