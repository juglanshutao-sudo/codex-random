# 参照和适用边界

- R survival 的 survfit.formula 在区间或左删失时使用 Turnbull EM，文档明确提到求解速度。这里输出迭代数和最优性差距。[survival 参考](https://www.stat.ethz.ch/R-manual/R-devel/library/survival/html/survfit.formula.html)
- icenReg 的 ic_np 将左右端点、端点开闭规则、精度及迭代限制作为输入。此实验明确只覆盖有限 (L,R] 及一个无协变量的独立总体。[icenReg 文档](https://cran.r-project.org/web/packages/icenReg/refman/icenReg.html)
- Fay 与 Shaw 的 interval 软件论文在第 2.2 节解释同巡检网格带来的表示不唯一，第 24–25 页介绍最大支撑单元、关联矩阵和 KKT 校验。采用其单元和质量的表示，将点估计附加的单元内分配约定明确列出。[interval 技术论文](https://cran.r-project.org/web/packages/interval/vignettes/intervalCensoring.pdf)
- Turnbull 提出任意分组、删失和截断资料的非参数迭代估计。这里复现无截断、有限区间的子问题。[Turnbull, 1976](https://doi.org/10.1111/j.2517-6161.1976.tb01597.x)
- 先前的模拟比较在部分删失场景观察到中点替代均方误差较低，本研究因此把中点作为正式基线。指标、生成分布和是否存在右删失均有差异，两组实测数字不能直接互换。[日本计量生物学会模拟研究](https://doi.org/10.5691/jjb.24.71)
