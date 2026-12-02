# 阶段记录

## V0 · 可证伪的原对偶算例

目标是确认定长动态规划的分子方向、势差方向以及上下界能在同一图上相合。实现了单分量精确 Karp 核心与独立的三环显式枚举，保存五条边、全部候选均值、顶点势及逐边剩余成本。[可执行实验](experiments/v0.py) · [原始结果](evidence/v0.json)

运行 `python -B experiments/v0.py` 得 −3/2、0、−1 三个环均值；DP 用 15 次扫描、5 次成功写入，返回 −3/2。势 [0,−7,−4] 给出剩余成本 [0,0,0,6,1]。V0 的环按固定图人工列举，只验证一个有环分量。

## V1 · 可交付的证书和基线对照

目标是覆盖任意分量、并列环、独立核验与异常证书。加入迭代 SCC、全图整数势、紧边 DFS、带 ID 的多重图输入和独立拓扑证书。独立基线枚举每条简单边环，求解、构证、核验分别计时。[求解器](solve.py) · [独立核验器](verify.py) · [精确枚举](experiments/baseline.py)

运行 `python -B -m unittest discover -s tests -v` 完成 7 组测试（含隔离检查器的子进程）。`python -B experiments/challenges.py` 记录 16 个拒绝原因及两类算法反例。`python -B experiments/study.py --output replay` 在 20,388 个基线样本及对应的两组权变换上完成核验，另有 12 次稀疏图计时。[原始数据](evidence/study/raw.csv.gz) · [验收结果](evidence/study/summary.json) · [反例输出](evidence/challenges.json)

适用范围为内存内可放下 DP 表的整数权有向多重图。稠密大分量、大位数图的吞吐量和与 C++ 库的性能差距仍未实测。已保留全部演示输入和复现实验命令，等待独立评审。
