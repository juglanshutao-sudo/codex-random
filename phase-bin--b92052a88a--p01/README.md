# Phase Bin · 仪表取整后，方差应当减去多少？

```sh
python3 phasebin.py case --shape uniform --step 0.8660254037844386 --phase 0.5 --out my-reading
```

标准差为 1 的均匀总体被四格等宽仪表读出。命令生成逐格概率账 `my-reading/cells.csv` 和结论 `my-reading/summary.json`。真实方差是 1，读数方差是 0.9375，减去格宽平方的十二分之一后得到 0.875。把相位改成 0 并换一个输出目录，校正的效果就会反转。

本实验面向处理过离散化读数的研究者。在已知输入分布时，它可以回答仪表分辨率、参考零点和输入分布形状对方差估计有多大影响。所有样例是本项目生成的解析总体，表中数字由程序实算。实际记录若只有分箱后的观测，潜在分布需要另行论证。

## 自己设置实验

```sh
python3 phasebin.py case --shape mixture --step 1 --width 0.12 --phase 0.25 --out my-mixture
python3 phasebin.py sweep examples/study.json --out my-study
python3 verify.py
```

`--shape` 可选 `uniform`、`gaussian` 或 `mixture`。给定物理格宽 Δ 和潜在标准差 σ，填入 `--step Δ/σ`，范围 0.03 至 12。相位在 0 与 1 之间，以格宽为单位；相位 1 周期回到 0。均匀支持区间是 [−√3,√3]。混合由两个等权正态峰构成，单峰标准差 s 通过 `--width` 设置在 [0.02,1]，峰位为 ±√(1−s²)。因此三个总体都有零均值和单位方差。表中方差乘以 σ² 可恢复物理单位。

复制并修改 [批量条件](examples/study.json) 可改变形状、步长和相位格点数量。`phase_intervals` 等于每周期分段数。输出目录必须是新路径。扫参结果同时保存实际使用的 `config.json`、逐条件原始结果 `sweep.csv` 和 `crossings.csv`。从结果中挑一行，以相同步长、相位和峰宽运行 `case` 即能复核其每一格。重复运行可以把已保存的 config.json 作为输入。程序采用 Python 标准库，在 CPython 3.12.14（Python Software Foundation License）上验证，无需安装额外依赖或联网。

## 怎样判断校正是否有帮助

令 Q 为最近格中心，e = Q − X。仪表的方差偏差等于 Var(e) + 2Cov(X,e)。若把 e 当作独立均匀噪声，就会预期方差高估 h²/12。为检验这项近似，在同一组格概率上比较 Var(Q) 和 Var(Q) − h²/12 的绝对偏差。原偏差大于 h²/24 时，后一估计更接近真值。这给出了扫描相位时可直接检验的胜负分界。

输出字段 `raw_bias`、`corrected_bias` 保留正负号；`abs_bias_gain` 大于零表示校正的绝对误差较小。`error_variance` 和 `x_error_covariance` 允许复算偏差恒等式。`corrected_negative` 会保留物理上无意义的负方差估计，以便识别过度校正。导出的格账中，`x1`、`error1`、`error2`、`x_error` 分别为 X、e、e² 和 Xe 在该格上的无条件积分，已经包含该格的质量权重。

研究协议和阈值在 V0 探查前写入[实验协议](research/protocol.md)。[全量双精度原始结果](evidence/study/sweep.csv)覆盖 3 个总体 × 6 个步长 × 33 个相位，包含每组的重复周期端点。

| 总体与 h | 相位 | 原偏差 | 校正偏差 | 对应的实测现象 |
|---|---:|---:|---:|---|
| 标准正态，0.5 | 0 | +0.020833 | < 10⁻¹⁴ | H1 在全部 32 个独立相位成立 |
| 均匀，√3/2 | 0.5 | −0.0625 | −0.125 | H2，支撑边缘落在格边，误差翻倍 |
| 同一均匀总体 | 0 | +0.125 | +0.0625 | 仪表移动半格后，校正误差减半 |
| 双峰，1，s = 0.12 | 0 | +0.000015 | −0.083318 | H3，峰中心附近舍入对方差影响很小 |
| 同一双峰总体 | 0.5 | +0.201982 | +0.118649 | 移动半格使校正占优 |

576 个独立设计点中，校正赢 427 个、原读数赢 149 个；35 个点的校正方差为负。这些计数取决于本实验选定的设计点。以 h = √3/2 的均匀总体为例，[分界表](evidence/study/crossings.csv)在相位 0.34375–0.375 和 0.625–0.65625 发现胜负互换。表中的范围是相邻采样点夹住的区间，两个相同标签的端点之间也可能另有交点。模型假设为无截幅连续信号、无限范围最近格量化、总体参数已知。实际样本方差的不确定性超出此处结论的适用范围。

## 两项计算难点

**尾部与相消。** 正态及混合的计算至少保留各峰均值左右 12 个单峰标准差，用 erfc 的同侧差求格概率。对丢弃的部分，使用 |Q| ≤ |μ| + s|Z| + h/2 并积分标准正态尾部的一、二阶矩。每个条件给出 `omitted_mass_bound` 与 `omitted_variance_effect_bound`。两项只约束截尾，浮点舍入另以 10⁻¹²(1+h²) 的工程容差处理；绝对收益小于等于该容差加两倍截尾界时标为平局。极细网格下的最后几个小数位不宜用来描述相位差。

**边缘与误差依赖。** 在 [边缘对齐算例](evidence/aligned/summary.json) 中，Var(e) = 0.0625、Cov(X,e) = −0.0625，两者的组合给出负的原偏差。[探查脚本](research/probe.py)在独立的有理数尺度上给出精确分数。验收另用逐格复合中点积分对照 54 格的 270 个原始矩，并检验相位反射、周期、过度校正、证据重放和命令行错误。

## 参照与差距

| 实读参照 | 参照中的能力 | 本项目实现及差距 |
|---|---|---|
| [Schneeweiss、Komlos、Ahmad，Symmetric and Asymmetric Rounding](https://epub.ub.uni-muenchen.de/1847/1/paper_479.pdf) | 从连续总体到组距数据的矩关系，并讨论非对称和概率舍入 | 对确定性最近格舍入逐格积分，展示近似的正例与负例。非对称规则和各类末位偏好尚未建模。 |
| [Widrow、Kollár、Liu，Statistical Theory of Quantization](https://isl.stanford.edu/~widrow/papers/j1996statisticaltheory.pdf) | 通过量化定理说明何时均匀独立噪声会给出正确矩 | 直接测二阶矩和依赖项，并给出截尾界。尚无输入特征函数的频域判据。 |
| [Widrow，A Study of Rough Amplitude Quantization by Means of Nyquist Sampling Theory](https://www-isl.stanford.edu/~widrow/papers/j1956astudy.pdf) | 从采样角度分析粗量化、量化误差及其矩 | 以粗糙格宽和窄峰设计观察方差校正失效。初版的相位交叉仍取决于离散网格密度。 |

参照仅通过外部链接提供，程序、配置与实验数据为本项目原作。没有复制论文图表或测量数据。

## 迭代记录

- **V0** 先写可反驳的三个假设，再运行 `python3 research/probe.py`。两种仪表相位的有理数结果保存在 [v0-probe.json](evidence/v0-probe.json)。这一探查只覆盖均匀总体。
- **V1** 将三种总体、协方差分解、可配置扫参、按格导出、截尾界与异常输入纳入同一入口。`python3 verify.py` 重放 594 行结果，含重复相位；验证 54 格的独立密度积分。当前交点以采样区间表达，峰宽、混合权重和舍入方式对应上面给定的模型范围。
