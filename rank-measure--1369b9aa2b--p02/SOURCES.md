# 参照与证据边界

- **McIntyre (1952)**。读了出版方摘要。每组只精测一个单位，各组取不同秩，牧草调查提供动机。V0 分别枚举两组，V1 为每个目标秩独立抽 k 个候选。我们的牧草重量由作者合成，不取自原试验。全文付费，未核验原始田块表。[出版方摘要](https://connectsci.au/cp/article-abstract/3/4/385/28646/A-method-for-unbiased-selective-sampling-using?redirectedFrom=fulltext)
- **Sevinç 等 (2019)**。读了 R Journal 全文 §2 步骤与图 1、§3 同伴变量函数、§4.3 重复试验及 §4.4 实例。其公开软件能用伴随观测选择原始单位，并在鲍鱼资料中用整重排序、估内脏重。此处 V1 提供预算与秩误差比较；尚不能输入伴随变量或真实配对记录。[R Journal 论文](https://journal.r-project.org/articles/RJ-2019-039/)
- **Frey (2018 报告；期刊论文 2020)**。读了作者的 JSM 会议摘要并交叉查看出版方索引摘要。均匀分布达到平衡设计完美排序的效率界；非平衡分配的最优分布及误排表现可能不同。我们的解析式仅用于平衡组、指定的独立乱排机制，不外推至非平衡设计。未取得期刊全文。[作者会议摘要](https://ww2.amstat.org/meetings/JSM/2018/OnlineProgram/AbstractDetails.cfm?abstractid=328941) · [期刊 DOI](https://doi.org/10.1080/03610926.2018.1543769)
- **Nahhas、Wolfe 与 Chen (2002)**。读了作者所在 Wright State 的论文摘要。该研究联合考察组大小、排序误差与操作成本。V1 固定单次精测与逐候选预筛两类费用；排序人力随 k 非线性变化等问题仍需现场估计。[作者机构存档](https://corescholar.libraries.wright.edu/comhth/530/)

代码、初始示例与说明为本项目原创。参考文献仅作方法归属。合成数据没有个人或实地观测记录。

V3 依据 Sevinç 等 §4.4 的配对数据设置，用 UCI 全部行重抽并精确计算整数预算边界，额外分析整重对于环数的价值。我们核看 UCI 的列顺序、缺失处理、全体行数和署名许可，从原始 CSV 提取三列。文章以整重作代理、内脏重作目标；环数实验是本项目扩展。对真实数据框的重复抽样仍不能估出现场费用或外部人群的精度。[R Journal §4.4](https://journal.r-project.org/articles/RJ-2019-039/) · [数据署名与校验](examples/DATA-SOURCES.md)
