# 阶段记录

|阶段|实际工作|核验入口|
|---|---|---|
|V0|登记前检验逆位置权重的可见性限制。在 W=10 的三点离散分布，精确总体均值 23/4、完整区间目标 11/4、校正后目标 3。|[算术程序](../evidence/pilot.py)、[原始输出](../evidence/pilot.txt)、[已固定方案](protocol.md)|
|V1|实现平稳初始化、带相关性的刷新过程、三种可观测估计、时点观测基线、事件日志入口、精确的尾部对照和整套矩阵实验。|[原始重复](../evidence/replicates.csv)、[边界样本](../examples/windows.json)、[精确窗口概率对照](../evidence/tail-witness.json)|
