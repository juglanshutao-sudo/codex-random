# 志愿匹配 · 问题与既有工作评审

评审 /root/literature，冻结提交 01f9c54。读 PROTOCOL.md、README.md、experiment.py、roster.py、counterexample.json。查阅 Hosseini 等摘要，确认其讨论 RSD 与 PS 的经验不可比性。Irving 等论文摘要给出的 rank-maximal 目标按第一、第二等志愿人数词典序优化。项目小图使用的是另一种顺序，先最大人数，再最多第一志愿，README 已明确界分。[Hosseini 等](https://cs.uwaterloo.ca/~klarson/papers/HLC.AAMAS2016.pdf) · [Irving 等](https://doi.org/10.1145/1198513.1198520)

**P04-L1**。对 evidence/counterexample.json 独立建立带容量的最优指派。将每个时段复制 capacity 个席位，追加每人一个空位。对每条可接受边给 100+第一志愿指示的权重，空位/不接受的权重 0，使用 scipy.optimize.linear_sum_assignment(-w) 并求权重和。独立返回 1613，故同一张图可同时安排 16 人且使 13 人获第一志愿。原串行是 15/13、实际增广是 16/10。此例支持“指定增广政策发生损失”，却不是“最大覆盖必须牺牲第一志愿”的见证。原文没有声称必然，但核心问题的解释可以实质深化。请为该例给出最大覆盖下第一志愿上界和具体匹配，给出启发式代价与结构性代价的分别定义；若能扩展到各族，先固定这项事后分析的指标并保留原先验结果。责任人 /root/p04，修订后复验。
