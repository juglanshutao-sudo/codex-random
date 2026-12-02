# Miller Anchor · 球贝塞尔双锚实验

从同一组实数输入出发，观察球贝塞尔函数的前推、回推和归一化怎样分别引入误差。运行预设实验可以重建 60 个案例、300 行端点数据。单例模式给出从 0 到 n 的完整轨迹，可用电子表格筛选。读者面向学习数值线性递推和特殊函数的研究者。

## 复现

在本目录使用 Python 3.10 或更高版本。

```sh
python -m pip install -r requirements.txt
python study.py run my-results
python study.py case 3.141592653589793 25 --margin 30 > my-pi-trace.csv
python -m unittest -v
```

实验只依赖 mpmath 1.3.0。计算过程离线、确定性，无需随机种子。支持有限正实数 1e−12 至 1000、最高阶和尾端裕量各 0 至 512。Python/libm 的函数舍入细节可能影响极端近根样本的末位。CSV 中保存用于参考运算的精确十六进制浮点输入。已运行的环境及输入输出见 [summary.json](evidence/summary.json)、[端点原始表](evidence/trials.csv)、[π 附近逐阶表](evidence/pi-trace.csv)。

## 假设与方法

对 x=1、3、8，n=20、30 六个主组，用 binary64 递推，取 N=n+30。事先设定的命题为每组双锚回推终阶相对误差均小于 1e−11，且均小于同输入的前推误差。任一组不满足即反驳。附加实验在两个 j₀ 零点和一个 j₁ 零点的相邻浮点数、更小自变量、n<x 与接近转折区的输入上比较各方法。裕量扫描固定相同的 n、x，N 随裕量变化。

由 jₖ₊₁=(2k+1)jₖ/x−jₖ₋₁ 前推；向后由 bᴺ⁺¹=0、bᴺ=1 递推，再恢复比例。从尾端产生的形状偏差、舍入和归一化都是潜在误差来源。尾端至少取 1 才能建立二阶初始对，CSV recurrence_steps 列记录实际递推长度。前推及回推是在相同输入和精度下比较，计算成本另列。前推采用稳定 j₁ 首值，同时给出直接计算 (sinc(x)−cos(x))/x 的对照。小 x 用 j₁ 幂级数作为稳健首值。

单锚分别用 j₀/b₀ 或 j₁/b₁ 归一化。双锚比例使 (s b₀−j₀)²+(s b₁−j₁)² 最小。实现先用 hypot 得单位方向再作投影；回推中按 2 的整数次幂重缩放，以独立指数记录每阶的缩放历史。anchor_share_j0 是 b₀²/(b₀²+b₁²)。它刻画两锚归一中零阶的权重。每条结果同时给出绝对、相对误差，零锚、非有限和舍入零分别留在表中。80 位对照来自 mpmath 半整阶柱贝塞尔 J，传入 binary64 x 精确对应的值。另有高阶小参幂级数独立测试。

## 观察

6/6 主组达到预设命题，双锚终阶相对误差最高约 3.70e−16，结论为**在声明网格内获得支持**。在最邻近 π 的双精度数，n=25、N=55 的零阶单锚相对误差约 0.740，双锚约 2.27e−16。另一方面 x=75、n=N=15 的双锚回推误差约 56.1%，前推约 2.04e−16。即使锚的方向稳定，错误的尾部边界也可能污染整条序列。裕量增加到 96 后同组双锚误差约 1.24e−15。实验限于正实参数、给定精度与列出的有限网格。物理场或复参数计算需要另外验证。

## 方法参照与差距

- SciPy 的 spherical_jn 说明把 x 大于阶数时的前推与小实参按定义求值区分开。此处显式公开每种方法的失败区间与代价。SciPy 支持复数、导数和向量计算。实际查看说明与实现入口，blob cfe05ddc2032051b64c378bccec9af601650f8bf。[SciPy](https://github.com/scipy/scipy/blob/main/scipy/special/_spherical_bessel.py)
- Boost.Math 在小 x 分支采用小参幂级数。这里用独立幂级数验证，并以两种 j₁ 首值呈现消去风险。Boost 的策略和精度类型覆盖更广。实际查看 sph_bessel_j_imp，blob a5303a0e44e3d8797ebf993c8174f6a4c9df7ee5。[Boost.Math](https://github.com/boostorg/math/blob/develop/include/boost/math/special_functions/bessel.hpp)
- mpmath 提供高精度 Jν，作为独立参考路径。双精度数值实现与参考分开求解；本项目没有吞吐量或通用数学库优越性结论。实际查看 besselj 的阶数与精度处理，blob e36d4c0ad33aecd6fb8bad4e6db1dcff02a2cc78。[mpmath](https://github.com/mpmath/mpmath/blob/master/mpmath/functions/bessel.py)

作者 /root/p03。批次 20261201-7c41e938，研究类 F，代码及数据为本批原创，外部依赖 mpmath 采用 BSD 3-Clause。详细阶段见 [研发记录](iterations.md)。

## 给自己的参数选择回推深度

```sh
python study.py depth 75 15
python study.py depth 75 15 --max-margin 7
```

depth 命令逐次移动回推起点，同时比较所需的全部阶数。裕量依次取 0、4、8、16、32，之后每次增加 32，最后一次可截在自选上限。对每阶取相邻两次估值差的绝对值，除以 atol + rtol × 两次估值绝对值的较大值，逐轮报告最大比值和对应阶数。默认绝对容差 1e−16，相对容差 1e−12。两个起点都达到 x 所在转折区后，最大比值连续两次 ≤1 才标 stabilized。若用完预算则标 limit-reached，可据 trace 观察剩余变动。

x=75、n=15 时，裕量 0 的终阶估值约 0.00210166，裕量 96 以后接近 0.00479142，裕量 160 达到两次确认；限定裕量 7 会返回 limit-reached。跨阶变化量的判断只反映起点敏感性。共同舍入偏差或下溢成零不能由这种判断排除，zero_outputs 会报告恰好为零的阶数。如需验证微小分量的相对精度，应取合适的 atol，并用 case 的独立高精参考检查对应阶。 [稳定实例](evidence/depth-75.json) · [预算不足](evidence/depth-capped.json)

[方法与实现评审](reviews/p04.md) · [问题与文献评审](reviews/p02.md) · [独立复现](reviews/p01.md)

[独立评审与复验](reviews/README.md)
