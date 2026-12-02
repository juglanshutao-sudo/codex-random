# Periapsis Bench · 近拱点求解实验

一颗天体在椭圆近拱点的方向错了多少？在本实验的 40 个输入中，22 个输入使只看绝对残差的 Newton 求解器以不超过 10⁻¹⁴ rad 的残差返回，但方向误差超过 10⁻⁶ rad。最极端一例的残差仅 1.17 × 10⁻²² rad，方向却相差 2.80 rad（约 160°）。该例的位置误差为 3.95 × 10⁻¹⁵ 个半长轴。方向和位移不同量纲，近拱点的焦距极小时，两者可以同时成立。

![预定网格按偏心率的迭代工作量、和只用残差停止时的方向误差](evidence/periapsis.png)

## 运行

Python 3.10+，研究参考解依赖 mpmath 1.3.0。有此依赖即可离线复现全套实验。新环境在项目目录运行以下命令。二进制浮点十六进制输入可以与 CSV 精确对应。

```sh
python -m pip install -r requirements.txt
python bench.py case 0x1.fffffffe00000p-1 0x1.0p-48
python bench.py study --out reproduced
python -m unittest -v
```

单例输出每种算法的偏近点角 E、停止原因、残差求值次数、平面坐标及误差。输入为偏心率 e 和以弧度计的均近点角 M，角度范围为 [−π, π]。负科学记数输入可写作 `python bench.py case -- .9 -1e-8`。用 `--tolerance 1e-18` 改动残差基线。批量命令生成 [原始输出](evidence/runs.csv)、[容差敏感性](evidence/sensitivity.csv) 和 [摘要](evidence/summary.json)。无须生成图片即可运行研究。若要从 CSV 重画图，另装 matplotlib 3.10.8 和 numpy 2.3.5，运行 `python plot_study.py reproduced`。

## 结果

按实验前的[协议](docs/protocol.md)，两项假设均在声明网格内获得支持。三次初值的残差求值次数中位数为 2，M 初值为 6，40 对均减少。浮点二分的中位数为 53。三种方法均在本次 64 次上限内结束。两种 Newton 使用相同的浮点区间更新和算术，初值计算成本不计入求值次数。本实验没有测试总耗时。

| 40 个主网格输入 | M 初值 | 三次初值 | 二分 | 只看残差 |
|---|---:|---:|---:|---:|
| 求值次数中位数 | 6 | 2 | 53 | 2 |
| 最大方向误差 / rad | 2.92e−16 | 2.75e−16 | 2.92e−16 | 2.80 |
| 最大位置误差 / a | 2.28e−16 | 2.28e−16 | 2.28e−16 | 3.05e−10 |

将残差阈值依次设为 10⁻¹⁰、10⁻¹⁴、10⁻¹⁸ rad，小残差但方向误差超过 10⁻⁶ rad 的个数分别为 28、22、17。最差输入在三个阈值下均以初值直接退出。均角改变一点会引起多大的偏近点角变化，由 1/(1−e cos E) 决定；从 E 转为真近点角 ν 又乘上 √(1−e²)/(1−e cos E)。逼近近拱点时两步都可能放大误差。

## 方法与数据

* `mean` 和 `cubic` 对 f(E)=E−e sin E−M 迭代。后者取 (1−e)x + ex³/6 = |M| 的正根作为初值。用数学初始界建立搜索区间，随后按 binary64 残差符号更新端点。Newton 提议落出搜索区间时取中点。邻近真根时符号可能因舍入而翻转，真根可能落在更新后的区间之外。数学上的唯一根来自 f′≥1−e>0。输入符号单独处理。
* `bisect` 采用相同残差，每步取中点。 `loose` 在相同 M 初值迭代中额外启用绝对残差提前停止。四种方法均记录计算得到的残差和高精度残差。 `analytic` 为圆轨道或 M=0 的解析解，`float_zero` 表示浮点残差为零，`adjacent` 为两边界浮点数相邻，`unchanged` 为更新后数值不变，`residual` 为达到松阈值，`limit` 为已用尽预算。数值停止状态本身不能证明误差小。
* |E|<0.5 时通过 E³ 起头的泰勒展开求 E−sin E，导数用 (1−e)+2e sin²(E/2)，轨道坐标用稳定的等价公式 x=(1−e)−2sin²(E/2)，y=√((1−e)(1+e)) sin E。长度均除以半长轴 a。
* 参考计算从二进制浮点输入的精确整数比分数起步，从 90 位十进制工作精度起步，非零 M 另加 max(0, ⌈−2 log₁₀ |M|⌉) 位、直接正弦和独立高精度区间二分，再计算真近点角和位置。角误差比较双精度 atan2(y,x) 与高精度 atan2，使用最短圆弧。E_error 与 ref_residual 各有单独列，误差指标数值同时包含求根与适用的坐标转换误差。
* 结果覆盖 40 个预定正均角输入、18 个常规对照和 10 个边界对照，四条方法合计 272 行。13 位以上的输入数字只是二进制浮点的标识。此网格并非轨道群体样本，求解误差也没有计入天体摄动或模型误差。

## 文献、范围与复现依据

1. Lynden-Bell, *An approximate analytic inversion of Kepler's equation*，阅读式 (5) 及讨论。线性与三次项的竞争给出了 M 随 (1−e)³ᐟ² 缩放的扫描方法。本项目使用局部截断三次式，论文还构造了适用于更宽角域的有理近似。[论文](https://doi.org/10.1093/mnras/stu2326)
2. Tommasini & Olivieri, *Two fast and accurate routines for solving the elliptic Kepler equation*，阅读 §2.1.3 的保括及 §4.1 的真近点角误差传播。此处用同一明示网格发布逐输入可比较的角度和位置误差，论文覆盖全角域的高性能 ENRKE/ENP5KE；本项目未复现其优化程序或性能。[论文](https://www.aanda.org/articles/aa/pdf/2022/02/aa41423-21.pdf)
3. NASA/JPL, *Approximate Positions of the Planets*，阅读第 3–4 步及 Newton 注释。据其椭圆轨道面坐标定义选择可独立检查的单位半长轴实验。本项目不使用行星历表或观测资料。[JPL 算法说明](https://ssd.jpl.nasa.gov/planets/approx_pos.html)

实现、生成参数、数据表和图均为本项目产生，外部公式由上述来源注明，无转载数据。mpmath 为 BSD-3-Clause 许可的运行依赖。[mpmath 项目](https://github.com/mpmath/mpmath) 开发记录在 [阶段日志](docs/stages.md)，一个完整运行样例在 [example.json](evidence/example.json)。

## 固定 M 的压力试验

主网格主动沿 M∝(1−e)³ᐟ² 取样，可能漏掉基本二分的坏条件。用固定的 12 个十进制 M 以及最小正 binary64 数，与 7 个偏心率交叉得到 91 个输入。原浮点二分法在 4 个输入耗尽 64 次预算。补充方法 `tight` 利用 1−cos t ≥ 2t²/π² (0≤t≤π) 积分得到 E−sin E ≥ 2E³/(3π²)，进而用 (16M/e)^(1/3) 收紧原上界。这使 4 个超限均恢复，并将最大求值次数降至 54。两个方法的中位数均为 53。这个事后发现独立于预先声明的两项假设。

当 |M|<2⁻⁹⁷⁰ 时，E 的三次修正相对线性项小于 2⁻¹⁷⁸¹；除松残差基线外，其余方法直接返回 M/(1−e)，记录为 `linear_limit`。这样规避了次正规残差因下溢而虚报零的问题。E_error_decimal 和 ref_residual_decimal 分别保留极小角误差和残差，position_error_over_radius 以该时刻的真实焦距为单位。运行 `python stress.py --out reproduced` 可重建 [全部 182 条压力记录](evidence/bracket_stress.csv)。命令返回 JSON 摘要，仓库里的 [bracket_summary.json](evidence/bracket_summary.json) 为一次实测。变体的性能结论仅针对这 91 个输入。


## 复核舍入对迭代方向的影响

在 E=0.51 的实测例中，binary64 残差为 +2.4286 × 10⁻¹⁷，直接用高精度计算相同的三个二进有理输入则得到 −8.0238 × 10⁻¹⁹。由于方程严格递增，这次更新将真根所在的一侧丢弃。状态 `adjacent` 只记录浮点搜索端点已相邻。对任意给定试探角，可按下例重建两个带符号的残差并核对更新方向。[实测输出](evidence/sign-audit.json)

```sh
python bench.py sign 0x1.fffffffffffffp-1 0x1.658b42bc95019p-6 0.51
```

[独立评审、问题与复验](docs/reviews/README.md)
