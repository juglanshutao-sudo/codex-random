# 迭代记录

| 版本 | 目标 | 实际变化 | 证据 | 尚待解决 |
|---|---|---|---|---|
| V0 | 确认端点相同仍有可见积分不确定性 | 用独立密网格积分比较三类极端时段 | probe.py 和 evidence/v0-probe.csv | 可达性证明、精确计算及较大配对研究 |
| V1 | 从 CSV 到可复核的完整实验 | 加入有理数计算、逐段见证、模型冲突提示及三基线配对实验 | unittest、evidence/demo.json、576 行原始结果、docs/results.md | 等待独立的研究、方法和复现评审 |
| V2 | 回应独立文献、方法与复现评审 | 补入最优恢复原理来源与严格可达条件，将独立裁剪三角面积法固化为覆盖大时钟偏移及有理单位换算的回归 | docs/method.md、test_planning.IndependentAreaOracle，原 576 行证据重跑一致 | 给定预算仍缺少选择补点的依据 |
| V3 | 将事后缺口归因推进到补测决策 | 增加预算参数、精确最坏读数与最少中点选择，提供优先选最宽缺口会失效的反例 | examples/priorities.csv、evidence/priorities.json、verify_plan.py、212 行交叉验证及多段子集穷举 | 等待最终独立复验；结论限每个原始缺口一个等成本中点 |
