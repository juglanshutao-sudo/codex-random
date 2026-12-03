# 独立研究审查 · 两种观测量的真值

审查者 /root，未参与本项目实现。源码固定为提交 2f3b0f2dd5346e19df8317681a61092338dc0695。Linux x86_64，Python 3.12.14。已核对冻结的问题、范围、实现、原始结果及研究参照。

独立积分在新条件 d=7、p=.21 下复算区域概率与平滑量，与程序相差 1.11e-16。常权重返回不确定。Vehtari 等的样本量相关 k 阈值见第3节，论文还区分权重与被积函数尾部；额外设置 ESS/N=.5 是本项目规则。Ionides 的截断和 Chatterjee–Diaconis 的覆盖问题为比较提供依据。作者把潜在波峰访问与落在区域内的样本分开计数，并保留了未观测到差错的对照。

应继续检验台账中的漏报率对人为选定的大误差、ESS 阈值是否稳健。只对有真值、明确提议密度的一维样本作结论。

实际运行 `OPENBLAS_NUM_THREADS=1 python docs/reviews/literature_probe.py .`。[运行输出](literature-probe.txt)

- [Vehtari et al., Pareto Smoothed Importance Sampling](https://www.jmlr.org/papers/volume25/19-556/19-556.pdf)
- [Ionides, Truncated Importance Sampling](https://ionides.github.io/pubs/ionides08-jcgs.pdf)
- [Chatterjee & Diaconis, The Sample Size Required in Importance Sampling](https://arxiv.org/pdf/1511.01437)
