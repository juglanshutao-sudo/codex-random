# P04 文献、假设与推断独立评审

项目 20261202-c7a91-P04，评审任务 /root/review_literature。审查版本 3eae1b1edbdb47b8f86237b69e46b7c8ce402545。检查 docs/preregistration.json、quadrature.py、study.py 的 load_errors/summarize、evidence/main/trials.csv、manifest.json 和 report.md。

## 文献与注册结论

Joe 与 Kuo 对二维投影质量的优化支持特定方向数下的变量映射研究，Owen 的删首点分析支持完整二次幂网。SciPy 文档说明实现采用 LMS 加数字平移，采用 Joe–Kuo 第 6 种搜索准则的方向数。Caflisch、Morokoff 与 Owen 区分以“前多少坐标”为基础的截断维度与以“多少阶相互作用”为基础的叠加维度。两种量对本实验置换的反应不同。 [方向数作者资料](https://web.maths.unsw.edu.au/~fkuo/sobol/) · [SciPy](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.qmc.Sobol.html) · [Owen](https://arxiv.org/abs/2008.08051) · [Caflisch 等作者论文](https://ww3.math.ucla.edu/camreport/cam97-01.pdf)

运行 `git show 3eae1b1:digit-order--c7a91--p04/evidence/main/trials.csv`，筛选 case=product、m=10，256 行逐列算 `sqrt(mean(error**2))`，依次为 0.00134441、0.00794571、0.02954639。比值为 0.16919908 和 0.04550154。相同点上早序、倒序配对，IID 单独取样；对两项比值整行重抽，符合方案。等权完全相同是严格对称性控制。两条确认性阈值获得支持，不能据此得出所有坐标排序策略、方向表或积分函数的结论。

## 发现与复测

1. **V2，明确哪种有效维度改变。** 对这个乘积，非空坐标子集 u 的 ANOVA 方差贡献为 ∏_{j∈u}(aⱼ²/3)。令 bⱼ=aⱼ²/3，则前 k 维解释比例为 [∏_{j≤k}(1+bⱼ)−1]/[∏_{j≤32}(1+bⱼ)−1]。按 99% 标准独立计算，早序截断维度 12、倒序 32；前四维解释各为 0.76714913、0.00000232286。各阶交互占比可从 ∏(1+bⱼz) 的系数得到，置换不改变其值；两种排序的 99% 叠加维度都是 3，一阶都占 74.6003%。增加这些数值以定位机制，并写清有限样本误差还受方向数投影质量影响。复测要求离散 ANOVA 方差之和等于解析函数方差，反转改变截断维度、保持各阶质量。
2. **V3，限定探索性排序。** 原始主要比较是两个极端映射，尚不能归纳某个排序规则一定有收益。可以在新独立 scramble 种子上加入预定的非极端固定置换或少量确定置换，报告相同预算、误差比、尾部贡献和各自截断维度。即使截断维度接近，特定维对投影也可能影响结果，故新工况须保持描述性。复测原始两个已经冻结的比值和原始 CSV 散列，并报告独立样本数；六个共享前缀预算不能充当六倍重复数。
