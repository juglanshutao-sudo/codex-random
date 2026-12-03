# 独立研究审查 · 熵偏差与迭代失败

审查者 /root，未参与本项目实现。源码固定为提交 2f3b0f2dd5346e19df8317681a61092338dc0695。Linux x86_64，Python 3.12.14。已核对冻结的问题、范围、实现、原始结果及研究参照。

从对称二点条件推得正则计划的线性费用 c/(1+exp(c/ε))。在三种新温度下直接运行求解器，绝对误差低于 1e-15，边际误差为零。Cuturi 第5节的线性费用、Schmitzer 的稳定化和 ε 延续、Feydy 对自费用的扣除是三种不同操作。归一化 ε、实际计算的 W² 和等预算比较必须维持同一套单位及起点。

完整比较须关闭独立方法评审所报直接法与对数法初值不一致。建议进一步用可计算上、下界说明实际应用中如何在未知精确答案时选取温度，测试证书松弛情况。

实际运行 `OPENBLAS_NUM_THREADS=1 python docs/reviews/literature_probe.py .`。[运行输出](literature-probe.txt)

- [Cuturi, Sinkhorn Distances: Lightspeed Computation of Optimal Transportation Distances](https://arxiv.org/pdf/1306.0895)
- [Schmitzer, Stabilized Sparse Scaling Algorithms for Entropy Regularized Transport Problems](https://arxiv.org/pdf/1610.06519)
- [Feydy et al., Interpolating between Optimal Transport and MMD Using Sinkhorn Divergences](https://proceedings.mlr.press/v89/feydy19a/feydy19a.pdf)
