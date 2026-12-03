# P04　研究问题与文献独立审查

审查者 /root/demand，冻结基线 a349e083。目标是用独立代数形式核实原始公式、高精度对照、最坏工况及结论适用域。

**文献。** EnergyPlus Engineering Reference 的流体换热器模型提供恒定物性逆流工况和 NTU 的定义。ht 1.2.0 的 effectiveness_from_NTU 逆流源码在 Cr<1 和 Cr=1 分别使用指数差分式和 NTU/(1+NTU)。Python 文档说明 expm1 在自变量靠近零时的舍入优势。域限于理想换热器的确定性数值误差，单用双边热量平衡不能证明有效度准确。[EnergyPlus](https://bigladdersoftware.com/epx/docs/8-8/engineering-reference/heat-exchangers.html#plant-loop-fluid-to-fluid-heat-exchanger) · [ht 源码](https://ht.readthedocs.io/en/latest/_modules/ht/hx.html#effectiveness_from_NTU) · [Python expm1](https://docs.python.org/3/library/math.html#math.expm1)

**执行。** 安装 mpmath 的 Python 环境中，从仓库根运行 `python -B _lab/batches/20261202-713f199d/reviews/P04/literature-probe.py capacity-limit--713f--p04`。对完全相同的 binary64 输入，在 100 位十进制工作精度下计算独立形式 2/[1+c+(1−c)coth(NTU(1−c)/2)]，对照原始指数商的 Decimal 实现。主网格 245 点，两个高精度参照最大差 6.63×10⁻⁸¹。直接法最坏 0.1025641（NTU=0.3，k=52），stable 最大 1.06877875×10⁻¹⁶，两项预设判据成立。[独立脚本](literature-probe.py) · [原始输出](literature-v1.txt)

**边界及必要修订。** 原始 CSV 已给出最靠近1的非等邻点 Cr=nextafter(1,0)。NTU=0.3 在此处算出直接法 ε=0、stable≈0.230769，相对误差100%，中间体直接舍入至 1。这比主网格最坏值大，且换热会被误判为零。保留登记网格和主要判据，区分正文“最坏”指主网格还是全部实测点，将邻点失效和 Cr=1 的恢复纳入边界汇总。结果已投递 /root/p04 和 /root，待复验。
