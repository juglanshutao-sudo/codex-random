# 迭代记录

| 阶段 | 问题与改动 | 可复验命令 | 原始证据 | 限制与后续 |
|---|---|---|---|---|
| V0 | 先写假设和阈值，用三个不同日历分别直接拟合两个频率 | `python spike.py` | [v0.json](../evidence/v0.json)，整日和缺失整日的功率差均为 0，真实抖动的差为 .727123 | 单次无噪声不能度量命中率 |
| V1 | 配对种子、全频搜索、并列分类、可调日历和单次输出 | `python estuary.py study --out runs/v1`；README 所列 case 和测试命令 | [逐次记录](../evidence/study/trials.csv)、[各组结果](../evidence/study/conditions.csv)、[可重开的案例](../examples/reflected/case.json)。五项测试通过，含独立三列最小二乘对照和 CSV 重开 | 单频合成数据；进一步改善失败案例解释性与独立参照验证 |
