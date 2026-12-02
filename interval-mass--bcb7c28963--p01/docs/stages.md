# 实验阶段

| 阶段 | 实际工作 | 可检查的输出 |
|---|---|---|
| V0 机制验证 | 两个手算似然及独立离散似然穷举，检验支撑质量和左开右闭的 CDF 端点 | validate.py；results/overlap.json |
| V1 完整实验 | 实现 CSV→拟合→JSON、双分布三机制配对模拟；保留超限和反例。自测以全量数据回放为验收。 | docs/protocol.md；results/raw.csv.gz；results/replicates.csv；results/summary.json；accept.py |

待独立评审核查非信息性假设、KKT 上界、模拟公平性、支撑识别与结果证据。拟议深化方向是为到限的两个 EM 样本提供独立约束优化参照，再考察在相位边际分布相同、寿命依赖性不同的日程中负结果是否仍成立。
