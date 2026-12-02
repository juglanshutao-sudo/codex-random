# 一手资料与取舍

1. Flajolet、Fusy、Gandouet、Meunier (2007)。读到图 3 的 α 常数、全零后缀处理、2.5m 小范围分支、输出空间 1/30 上限后的大范围补偿。A、B 在同一寄存器上隔离小范围修正。B 仅包含论文的小范围分支。论文 1.04/√m 是渐近标准误，不是逐条保证。[作者论文](https://algo.inria.fr/flajolet/Publications/FlFuGaMe07.pdf)
2. Ertl (2017)。算法 4 保存寄存器直方图，算法 6 分别使用空寄存器与饱和寄存器修正两侧偏差；论文以多组寄存器模拟检验估计。这里额外保留原始向量做逐次回放，用全饱和向量观察无界强度模型发散。对于本工具的 uint64 输入，键域和已读记录数另给确定上界。[算法与实验](https://arxiv.org/pdf/1702.01284)
3. Redis 官方文档。查看 PFADD、PFCOUNT 和 PFMERGE 工作流，包含访客去重实例与固定内存说明，采用重复键和重叠分片作为语义检查。64 寄存器的研究规模及输出与 Redis 生产配置不同。[官方说明](https://redis.io/docs/latest/develop/data-types/probabilistic/hyperloglogs/)

原始代码与数据均自行构造，仅链接外部资料。用户需求根据 Redis 的公开使用方法推断，本项目没有使用生产客户数据。没有把受控实验的比较作为发明新估计器的主张。
