# P03 问题、已有工作与结论审查

独立评审任务 `/root/review_lit`。V1 提交 `1288e6532b7a74f988e77b47f1a07f7b9b129745`。阅读批次章程和 `research/p03.md`；该记录在实现前指定了 6100–6119、32×32 格、24 对编辑、按种子求比后取中位数及 0.5 门槛。运行前用 `git diff --name-only <提交> -- <项目目录>` 核实代码、说明和证据一致，另有项目状态元数据。Linux，Python 3.12.14。

**工作量假设在声明范围内获得支持。** 独立用 Python csv 从 `evidence/steps.csv` 按条件和种子汇总，排除第零步。20 组局部编辑的有效弹出中位比为 0.2227956，4 组广域编辑为 1.4923006。若把陈旧弹出也计入，两者分别为 0.2361983 和 2.4469836。工作量的解释属有效弹出，无法直接换算为时间。逐次恢复到初图的选边机制保证局部重复，限制对持续累计变更的外推。

核对 Koenig 等原文图 6 的双键、rhs 更新、局部一致性终止及改边更新；正整数四邻接边保证单位曼哈顿启发一致。NetworkX 源码的缓存和跳过陈旧项属实现参照，其平局用入队序号；本项目主比较定义自己的共同顺序。Moving AI 的公开格式注明八邻接对角线距离和禁止切角，项目明确限于自生成四邻接地图。保留 LPA* 的文献归属。[Koenig 等图 6](https://idm-lab.org/bib/abstracts/papers/aij04.pdf) · [NetworkX](https://networkx.org/documentation/stable/_modules/networkx/algorithms/shortest_paths/astar.html) · [Moving AI](https://www.movingai.com/benchmarks/formats.html)

**中等问题 L03，负责人 P03，V1 待复验。** 用 2×1 单边图，起终点 0、1，初始边权 3，顺序输入保持权重 3、关闭、再次关闭。实际执行 `python -B study.py replay <json>`。四步返回代价 3、3、null、null，与手算一致。初图后报告的 edits 为 [1,1,1]、touched_prior_path 为 [1,1,0]。只有第二个事件改变了边，因此实际修改数均应为 [0,1,0]，该边所在的前一路径实际受影响数也为 [0,1,0]。程序把事件中列出的赋值直接计作发生修改，偏离 README 对这两列的定义。建议计数前对比原值，或分别导出请求数和实际数。正式生成器的这些事件均改变权重，上述独立重算的论文主结果不受影响。

## V3 独立复验

受审提交 `6b66afe5913dcf72d2247a29fe09ab46d0daf74d`，工作区受审文件与提交一致。重放首次审查留存的同一份 `noops.json`，后三步 requested_edits=[1,1,1]、edits=[0,1,0]、touched_prior_path=[0,1,0]，与手工真值相同。重跑 `python -B study.py benchmark /tmp/review_lit/p03-v3-main`，登记套件共核对 1188 个状态，主要有效弹出比 0.2227956，广域比 1.4923006。

重跑 `python -B stress.py /tmp/review_lit/p03-v3-stress`，对实际导出的 1024 行另用 Python 按模式及种子汇总；八张地图各 64 步，累计修改下，均匀改边的中位比 0.1018344，路径定向改边为 0.5754401；断连次数分别 214、192。每个模式恰好 512 项实际更改。第二个中位比超过主要阈值，印证持续变边可改变结论。该实验明确另列，不计入原有留出种子及判据。**L03 关闭，V3 在问题、文献及结论审查范围内通过。**
