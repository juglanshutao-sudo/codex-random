# 教学需求与参照

面向学习内存调度的读者，一张只列吞吐或平均时间的表很难说明某个早到请求何时被越过。本项目将同一组到达事件交给两条规则，让读者逐拍寻找重排的具体节点。下列论文讨论了重排造成的延迟，另两项开源实现说明真实调度器使用的附加条件。这里没有收集课堂学习效果数据。

| 实际核对的材料 | 与项目的具体比较 |
|---|---|
| Kim 等，RTAS 2014，*Bounding Memory Interference Delay in COTS-based Multi-Core Systems*，正文描述 bank scheduler 的两条优先级，第 II 节对 row hit 与 row conflict 的说明。[论文 PDF](https://people.inf.ethz.ch/omutlu/pub/bounding-memory-delay-in-multi-core_rtas14.pdf) | 论文指出，同一银行中行命中优先，平局优先老请求；早到请求可能更晚获得服务。教学机把这组选择条件转成可复查的 `passed` 列。论文还分析 rank、bus 与跨核干扰，这些不在本时钟内。 |
| Ramulator，`Scheduler.h`，FCFS、FRFCFS 与 FRFCFS_PriorHit 的比较器，第 160–205 行。[固定版本源码](https://github.com/CMU-SAFARI/ramulator/blob/214f635845214adf030367939655d172ef0fed5f/src/Scheduler.h#L160-L205) | FCFS 比较到达时间；FRFCFS 先调用控制器的 `is_ready`；PriorHit 把 `is_ready` 和 `is_row_hit` 结合。同一模型中也有多种优先规则。本项目只在整条请求结束后调度，故将第二规则直接命名为“开行命中优先”。 |
| gem5，`DRAMInterface::chooseNextFRFCFS`，行匹配与发列命令的时机，第 60–147 行。[固定版本源码](https://github.com/gem5/gem5/blob/9d368896ce119c17e1289dcbb18f33624724b843/src/mem/dram_interface.cc#L60-L147) | 源码同时检查 `bank.openRow == pkt->row` 和 `col_allowed_at <= min_col_at`，还查找能掩蔽银行准备时间的其他候选。本项目保留公开的开行状态和 PRE 的旧行目标；三个命令成本逐项相加，便于用手算检验。 |

论文原 PDF 的 SHA-256 为 `e1b1169cf42b97f6ce6c79f7e7bb67868cabd887a8e2a5db7ca429b4968058a1`。两个固定提交的原始文件已下载并与阅读的分支文件逐字节核对。实验数值来自 examples 中的请求表，其单位为模型拍。
