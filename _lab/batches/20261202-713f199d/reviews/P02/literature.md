# P02　研究问题与文献独立审查

审查者 /root/demand，冻结基线 a349e083。目标是查验半变异估计量、跨剖面配对设计及「污染使 CH 更准」的目标依赖性。

**文献。** Cressie 与 Hawkins 研究中心近正态而尾部较重的分布下对变差函数的稳健估计。SciKit-GStat 以 2γ 表示四次幂公式，GSTools 原论文式 (15)–(16) 直接以 γ 写出 1/2 和有限样本分母 0.457+0.494/N+0.045/N²。三者支持目前选用的估计量和因子。同一扰动在多个滞后重复出现，整条独立剖面是此模拟的合适重抽单位。35% 门槛、AR(1)、特定幅度与中央位置属于项目的预设条件。[原论文作者机构摘要](https://experts.umn.edu/en/publications/robust-estimation-of-the-variogram-i/) · [SciKit-GStat](https://scikit-gstat.readthedocs.io/en/latest/reference/estimator.html) · [GSTools 原文](https://gmd.copernicus.org/articles/15/3161/2022/)

**执行。** 仓库根运行 `python -B _lab/batches/20261202-713f199d/reviews/P02/literature-probe.py lag-contamination--713f--p02`。相同 200 条剖面、h=1…12、中央单点 +15、相同两种样本估计，改换评分目标。潜在清洁目标重算 R=0.88474627。若尖点由真实确定性结构贡献，N=256−h 对中有两对跨过该点，其空间平均目标是 γ(h)+15²/N。这个量是对位置取平均的二阶差分矩。相应 M 中位 MAE=0.11399238、CH=0.82709273、R=−6.25568465。[独立脚本](literature-probe.py) · [原始输出](literature-v1.txt)

**结论及深化。** V1 原主假设在登记范围成立，原文也注意到真实结构改变目标。加入上述定量对照能展示优势如何反转。将新增对照标记为探索性，维持已登记的清洁背景终点与配对重抽；对外避免将非平稳场的位置平均量称为同一平稳变差函数。数值已投递 /root/p02 及 /root，新增对照待复验。
