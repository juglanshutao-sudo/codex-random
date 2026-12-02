# 球贝塞尔阶数递推和归一化

候选替换。此前固定独立伯努利尾概率的重要抽样与登记 #693 直接重合。基线 `b600bf021b720ebe53af1897318505e79a3f2be0`，721 项，未找到球贝塞尔阶数递推和归一锚点研究。

**体验** 给定正实数 x、最高阶 n、尾端裕量，生成逐阶的上推、Miller 回推结果、两锚归一、参考值、条件与误差表。探索对象是数值计算，重点是同时区分阶数不稳、起点截断误差和归一病态。

**公平比较** 各方法给定相同 x、需要输出的阶数和精度，显式列出多做的回推步数。上推从 sin(x)/x 和 sin(x)/x²−cos(x)/x 开始，回推从 N=n+margin 设置 b[N+1]=0、b[N]=1。逐步重缩放应同步缩放待保留的 b。与 j₀ 单锚、结合 j₀/j₁ 最小二乘投影的双锚比较。在 j₀ 接近零、j₁ 接近零、两根之间的点都做测试，区分近零时绝对误差和按量级归一误差。单列小 x 的 j₁ 初值消去及直接式的影响。对照高精 mp 的半整阶 J；高精参数用已实际存储的二进制 x 值，不用理想 π 替代近 π 的浮点。

**预注册的可反驳命题示例** 双精度、x∈{1,3,8}、n∈{20,30}、N=n+30 时，双锚回推相对于 80 位半整阶真值的相对误差全部小于 1e-11，严格小于前推；所有比较指标给完整原始表，命题失效保留反例。反向扫描 n<x 及 N=n 的截断作为边界。锚点试验在 π、2π 的可表示邻点测 j₀ 单锚失效的量级；若未改善，如实报告。定阶参考应检验球贝塞尔显式函数或小阶小参级数等不同方法，不把递推残差接近零单独当作正确性证据。

**立项时实际查看** SciPy 源码 / 文档给出应用向上递推的实参区间和小参数替代；Boost.Math 提供小参数级数的另一条路线；mpmath 普通贝塞尔函数可提供任意精度的独立参考。各项涉及源码阅读，未测上游性能。以本项目的误差地图、失效反例和报告可复核性作为比较点。

- [SciPy spherical_jn](https://github.com/scipy/scipy/blob/main/scipy/special/_spherical_bessel.py)，blob cfe05ddc2032051b64c378bccec9af601650f8bf，43–45 行
- [Boost.Math bessel.hpp](https://github.com/boostorg/math/blob/develop/include/boost/math/special_functions/bessel.hpp)，blob a5303a0e44e3d8797ebf993c8174f6a4c9df7ee5，164–184 行
- [mpmath besselj](https://github.com/mpmath/mpmath/blob/master/mpmath/functions/bessel.py)，blob e36d4c0ad33aecd6fb8bad4e6db1dcff02a2cc78，15 行起
