# 研究依据与边界

实习彩票组织者需要向参与者解释：一个排队规则生成的结果可以逐次看似合理，但在公布抽签结果之前，却可能存在让不同参与者都更愿意接受的概率交换。Bronfman 等记录以色列 2014 年医学生实习分配实施过程。该文使用医院容量、个体概率与额外优化，设置不同于四席实验。这里取其真实的解释需求，四席偏好资料均为人工构造或枚举。[实施研究，2015](https://pmc.ncbi.nlm.nih.gov/articles/PMC4422147/)

| 参照 | 取用的方法 | 本实验可核对之处与边界 |
|---|---|---|
| Bogomolnaia 与 Moulin，《A New Solution to the Random Assignment Problem》(2001) | 同速进食规则，逐阈值比较和无环判据 | 展开每段进食时间与同时耗尽事件，把交易边还原到具体持有人。文献覆盖一般规模及策略性质，本实验的普查限定四人。 [论文](https://eprints.gla.ac.uk/86600/) |
| Abdulkadiroğlu 与 Sönmez，《Ordinal efficiency and dominated sets of assignments》(2003) | 区分确定分配集合与边际随机分配的效率 | 枚举各排队顺序，再报告概率矩阵能否获改进。文献分析彩票支持集的支配；工具使用席位交易环作证。 [论文](https://scholars.duke.edu/publication/756537/) |
| Aziz、Brandt 与 Brill，《The Computational Complexity of Random Serial Dictatorship》(2013) | 计算精确 RSD 概率有计数复杂性瓶颈 | 完整枚举小规模，复现不依赖抽样或随机种子。单例上限为 7 人，普查上限为 4 人，未求解大市场。 [论文](https://arxiv.org/abs/1304.3169) |

历史索引里的《稳配证词》研究双边稳定匹配极值，《Partner Witness》核验能否匹配指定的一对人，《SeatForge》考察改填志愿，《志愿顺位》比较确定分配的秩与覆盖。本文观测量为开奖前的个人边际份额、交易环、逐阈值差额；实验中席位没有偏好或优先级。
