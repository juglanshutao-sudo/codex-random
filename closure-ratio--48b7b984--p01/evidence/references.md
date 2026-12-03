# 参照阅读与取舍

阅读日为 2026-12-02。

| 阅读的原始资料 | 核对的具体内容 | 对本实验的影响和差距 |
| --- | --- | --- |
| Aitchison《The One-hour Course in Compositional Data Analysis》“Subcompositional coherence”式（5）和土样例 | 两人对同三种土样观察四项或去水后三项，文中给出一对成分的 r 从 +0.5 变为 −1；每行的两成分比值不变。后文列举家庭支出组成 | 以完整四项与删一项的三项比较为主，另构造预算并让第三项份额随行改变，扫描分母强度。教程还讨论 simplex 距离和扰动，本项目只处理一对成分。[原文](https://www.iamg.org/images/File/documents/bios/Krumbein_recipients_pdfs/1997-Aitchison-One-hour-course-reduced.pdf) |
| Lovell 等 2015《Proportionality》图 3、补图 S3 与式（2） | 同一批样本的绝对量与相对量产生不同相关，去掉若干高丰度项会改变相关。文章的 φ 使用方差比来衡量比例关系 | 固定行、量纲和目标对，分别报告原值与份额相关，并报告对数比的样本方差。输出的 VLR 是未归一化量；本文的 φ、聚类均超出本实验范围。[论文](https://doi.org/10.1371/journal.pcbi.1004075) |
| scikit-bio《pairwise_vlr》0.7.5-dev 的参数与 Examples | 输入行是样本，列是成分，默认 ddof=1；对指数构造的三个成分，其三项结果是 3、27、12 | 黑盒测试分别重算三对，见 v1-checks。采用同一自由度，但提供一次指定目标对和删项追踪，不提供成分距离矩阵或零值屏蔽。[官方示例](https://scikit.bio/docs/dev/generated/skbio.stats.composition.pairwise_vlr.html) |

文献直接展示了组成比例对分母的敏感性；将“从支出表中勾选部分项目后再求百分比”作为使用场景是本项目的推断。合成表的行没有当作消费调查记录。
