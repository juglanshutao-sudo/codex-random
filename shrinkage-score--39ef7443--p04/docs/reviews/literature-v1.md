# 独立研究审查 · 损失函数的选择

审查者 /root，未参与本项目实现。源码固定为提交 2f3b0f2dd5346e19df8317681a61092338dc0695。Linux x86_64，Python 3.12.14。已核对冻结的问题、范围、实现、原始结果及研究参照。

对含旋转非对角总体的5维样本直接计算协方差矩阵的归一化Frobenius损失，以及每维期望对数损失。三个收缩系数下和程序差在9e-16内。Ledoit–Wolf 和 Chen 等以矩阵恢复风险为目标；Donoho 等的尖峰渐近模型支持考虑损失依赖，但不能把其最优非线性特征值收缩结论套到这里的离散线性路径。原文确实说明采用的 OAS 小样本约定。

建议将一次排名翻转的强度和实际损失代价区分，给出若按另一把尺选择，损失究竟增加多少。需保持独立样本矩阵为重复单位。

实际运行 `OPENBLAS_NUM_THREADS=1 python docs/reviews/literature_probe.py .`。[运行输出](literature-probe.txt)

- [Ledoit & Wolf, A Well-conditioned Estimator for Large-Dimensional Covariance Matrices](https://perso.ens-lyon.fr/patrick.flandrin/LedoitWolf_JMA2004.pdf)
- [Chen, Wiesel, Eldar & Hero, Shrinkage Algorithms for MMSE Covariance Estimation](https://arxiv.org/pdf/0907.4698)
- [Donoho, Gavish & Johnstone, Optimal Shrinkage of Eigenvalues in the Spiked Covariance Model](https://arxiv.org/pdf/1311.0851)
