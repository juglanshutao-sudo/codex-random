# 两股流体的热容率几乎相等时

在同一台理想逆流换热器的三个几乎相同的工况中，直接分式依次报出 30.0、0.0、20.77 kW，稳定计算三次都约为 20.77 kW。中间工况位于热容率比恰好等于 1 的最后一个浮点邻点，双边能量残差也恰为零。热工学习者和数值软件开发者可以在本地重算每个值。

![主网格的绝对误差与 NTU 为 0.3 时最后两个非等邻点和精确平衡点的热负荷](evidence/capacity.png)

左图每个点取同一热容率比下五种 NTU 的最大绝对误差。右图给出 NTU=0.3 时，间隙依次为 2⁻⁵²、2⁻⁵³ 和零的热负荷。热侧入口 80 °C、冷侧入口 20 °C，热侧热容率为 1500 W/K。

## 用法

Python 3.10+，核心命令和测试仅用标准库。实验环境为 Linux、CPython 3.12.14、binary64。画图使用 Matplotlib 3.10.8。所有计算在本地运行。以下命令在项目目录执行。

```bash
python3 -B capacity.py point --ntu 0.3 --cr 0.9999999999999998
python3 -B capacity.py sweep --out /tmp/capacity-replay
python3 -B mesh.py --out /tmp/capacity-replay/mesh.csv
python3 -B -m unittest -v
python3 -B plot.py /tmp/capacity-replay/sweep.csv /tmp/capacity-replay/capacity.png
```

`point` 返回四个方法的输入、有效度、参考值、误差、热负荷、出口温度及温变 `hot_drop_K` / `cold_rise_K`。`energy_residual_W` 使用已舍入的两个出口绝对温度反算，`cold_change_lost` 与 `hot_change_lost` 标记非零温变叠加入流温度后被舍成零的情形。十六进制 Cr 可精确辨认输入。零传热的相对误差与无限冷侧热容下的能量残差留空。请将重建输出写入自选目录。

## 问题与方法

稳态、单程、绝热逆流、恒定物性，无相变的有限热容率工况使用 Cr=Cmin/Cmax、NTU=UA/Cmin。Cr=0 作为一侧等温的数学极限。设 d=1−Cr、f=exp(−NTU·d)。有效度 ε=Q/[Cmin(Th,in−Tc,in)]。切换到恰好平衡时的极限 ε₀=NTU/(1+NTU) 很容易，最后几个仍然不等的浮点邻点才是本题的困难。历史项目 pinch-mean 衡量由给定端差推算对数平均温差时的模型偏差，这里的自变量是热容率比。

| CSV 方法 | Cr<1 时的操作 | 检验目的 |
| --- | --- | --- |
| direct | (1−f)/(1−Cr·f) | 直接移植逆流公式 |
| numerator | 令 a=−expm1(−NTU·d)，保留分母，计算 a/(1−Cr·f) | 单独修复分子 |
| threshold | d≤10⁻⁶ 时套平衡极限，其他点用 stable | 隔离提前切换带来的近似误差 |
| stable | a/(d+Cr·a) | 通过 1−Cr·f=(1−Cr)+Cr·(1−f) 同步修复分母 |

四种方法均在 Cr=1 使用精确连续极限。极小自定义 NTU 下，若浮点乘积 NTU·d 已进入次正规范围，stable 用 NTU/(1+Cr·NTU) 避免该乘积的舍入吞掉整个结果。对双精度量级，这一支中 (1−exp(−x))/x 与 1 的偏差远低于机器精度。

[预先记录的假设](docs/protocol.md)指定 NTU 为 0.1、0.3、1、3、10，Cr=1−2⁻ᵏ，k=4…52。245 个主工况的每种方法都有一条观测。另有 18 个对照工况，包括 k=53、Cr=0/1 与 NTU=0，共 1,052 条原始观测。参照以 Decimal.from_float 精确读取同一组二进制输入，从原始分式生成 80 个有效十进制位。计算指数差时按自变量量级留出消减保护位。绝对误差使用浮点结果的精确十进制转换与参照直接比较。

## 结果

**在声明范围内获得支持。** 直接分式至少一点绝对误差超过 10⁻⁴，完整改写的最大值低于 10⁻¹⁴。每一种固定 NTU 的 49 个点构成 48 个相邻对，全网格共 240 对。理论有效度随 Cr 增大应下降。

| 方法 | 主网格最大绝对误差 | 对应 NTU、k | 出现反向上升的相邻对 |
| --- | ---: | --- | ---: |
| direct | 0.102564 | 0.3，52 | 16 |
| numerator | 0.0307692 | 0.3，52 | 110 |
| threshold | 3.94080×10⁻⁷ | 10，20 | 0 |
| stable | 1.06878×10⁻¹⁶ | 10，19 | 1 |

stable 的一次上升为 1.39×10⁻¹⁷。直接法在主网格最坏工况中，Cr 的十六进制为 `0x1.ffffffffffffep-1`，ε 约为 0.333333，参照约为 0.230769。用同一个有效度构造两个出口，本来就会使能量收支近似闭合。因此即使主网格中四种方法的 ε 全都落在 [0,1]，且热负荷残差绝对值均小于 2.2×10⁻¹¹ W，有效度仍可出现上述误差。研究检验确定性浮点实现，实际设备的传热系数、污垢和测量误差不在范围内。指数函数的最后一位和严格上升计数可能随数学库变化。

**最近邻点。** 全部 263 个工况中，最大的直接法误差来自对照组。NTU=0.3、Cr=`0x1.fffffffffffffp-1` 时，指数舍入为 1，直接分子为零。参照 ε=0.230769，直接有效度与热负荷均为零，整笔 20.77 kW 的热量消失；用该结果反算的冷热侧残差也是零。Cr 回到精确的 1 后，平衡分支恢复 20.77 kW。`summary.json` 中每种算法的 `worst`、`boundary_worst` 和 `all_worst` 分别汇总主网格、18 个对照和全部 263 个工况。

**温度分辨率。** 运行 `python3 capacity.py point --ntu 1 --cr 1e-18`。稳定法热负荷为 56,890.85 W，冷侧应升温 3.79×10⁻¹⁷ K，加到 20 °C 的入口温度后出口仍显示 20 °C。`cold_change_lost=true`，从舍入出口反算的残差达全部热负荷。该工况只用于说明极小温差输出的分辨率，独立于预注册网格。

## 用分段传热复核最近邻点

[分段程序](mesh.py)用单元内两个端点平均温差计算热通量。把坐标沿热侧取向、初始两流温差先归一为 1。每段传递无量纲热量 q=h·(ΔT入+ΔT出)/2，同时满足 ΔT出=ΔT入−(1−Cr)q，其中 h=NTU/段数。逐段累加得到单位初始温差的总传热 H。实际两流在热侧入口处的温差为 1−Cr·ε，代入 ε=H·(1−Cr·ε) 即得物理边界对应的有效度。此求解器完全由局部热平衡和入口边界构造，每格的步幅须满足 h(1−Cr)≤2。

[7 个工况、4 档网格的原始记录](evidence/mesh.csv)中，NTU=3、Cr=0.35 的有效度误差在 16 格时为 2.47×10⁻⁴，增至 64、256、1024 格后依次为 1.55×10⁻⁵、9.66×10⁻⁷、6.04×10⁻⁸。最近邻工况的 1024 格解为 0.230769230769231，交叉检验了该点应有正热负荷。分段离散误差会随工况与网格变化；80 位参照仍承担主实验的浮点误差测量。

[完整 CSV](evidence/sweep.csv) · [分方法最坏工况和边界统计](evidence/summary.json) · [三点先导实验](evidence/v0.csv) · [阶段记录](docs/iterations.md) · [独立审查与修订](REVIEW.md)

## 公开参照

- 实际查阅 EnergyPlus 8.8 工程手册的流体换热器模型，核对热容率、NTU 与逆流关联式。项目复现其中一个理想稳态构型。[EnergyPlus Engineering Reference](https://bigladdersoftware.com/epx/docs/8-8/engineering-reference/heat-exchangers.html#plant-loop-fluid-to-fluid-heat-exchanger)
- 查阅 ht 1.2.0 的有效度文档与 Python 源码，确认逆流分支采用分式和恰好相等时的极限。这里独立实现同一分式作为对照，未运行 ht 或评估它的其他构型。[ht 说明](https://ht.readthedocs.io/en/latest/ht.hx.html#ht.hx.effectiveness_from_NTU) · [ht 源码](https://ht.readthedocs.io/en/latest/_modules/ht/hx.html#effectiveness_from_NTU)
- 查阅 Python 数学库和十进制算术手册，核对小自变量的指数差与输入精确转换行为。项目另外检验指数差传播到整个换热器分式的效果。[math.expm1](https://docs.python.org/3/library/math.html#math.expm1) · [Decimal.from_float](https://docs.python.org/3/library/decimal.html#decimal.Decimal.from_float)

代码、生成数据和图均在本项目中制作。未复制外部数据或图。负责人为本批 P04，独立审查由批次负责人协调。

[独立终验](../_lab/batches/20261202-713f199d/reviews/P04/README.md) · [需求与参照](../_lab/batches/20261202-713f199d/references.md) · [批次集成测试](../_lab/batches/20261202-713f199d/integration-tests.md)
