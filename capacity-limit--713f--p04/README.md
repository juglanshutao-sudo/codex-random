# 两股流体的热容率几乎相等时

在逆流换热器的一组可复算工况中，常见教科书分式给出 30.0 kW 的热负荷，高精度参照为 20.77 kW。两个出口温度都偏离约 6.15 °C，但冷热两侧按出口温度回算的热负荷仍然相等。这个离线实验供热工学习者和数值软件开发者检查公式移植后的浮点误差。

![245 个工况的四种计算方法最大误差与最坏直接法工况的出口温度](evidence/capacity.png)

左图每个点取同一热容率比下五种 NTU 的最大绝对误差。右图采用热侧入口 80 °C、冷侧入口 20 °C，且热侧热容率为 1500 W/K。柱高为摄氏温度，数值标在柱顶。

## 用法

Python 3.10+，核心命令和测试仅用标准库。实验环境为 Linux、CPython 3.12.14、binary64。画图使用 Matplotlib 3.10.8。所有计算在本地运行。以下命令在项目目录执行。

```bash
python3 -B capacity.py point --ntu 0.3 --cr 0.9999999999999998
python3 -B capacity.py sweep --out /tmp/capacity-replay
python3 -B -m unittest -v
python3 -B plot.py /tmp/capacity-replay/sweep.csv /tmp/capacity-replay/capacity.png
```

`point` 返回四个方法的输入、有效度、参考值、误差、热负荷、出口温度和冷热侧热负荷差。十六进制 Cr 可精确辨认输入。零传热的相对误差与无限冷侧热容下的能量残差留空。请将重建输出写入自选目录。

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

| 方法 | 最大绝对误差 | 对应 NTU、k | 出现反向上升的相邻对 |
| --- | ---: | --- | ---: |
| direct | 0.102564 | 0.3，52 | 16 |
| numerator | 0.0307692 | 0.3，52 | 110 |
| threshold | 3.94080×10⁻⁷ | 10，20 | 0 |
| stable | 1.06878×10⁻¹⁶ | 10，19 | 1 |

stable 的一次上升为 1.39×10⁻¹⁷。直接法最坏工况中，Cr 的十六进制为 `0x1.ffffffffffffep-1`，ε 约为 0.333333，参照约为 0.230769。用同一个有效度构造两个出口，本来就会使能量收支近似闭合。因此即使四种方法的 ε 全都落在 [0,1]，且热负荷残差绝对值均小于 2.2×10⁻¹¹ W，有效度仍可出现上述误差。研究检验确定性浮点实现，实际设备的传热系数、污垢和测量误差不在范围内。指数函数的最后一位和严格上升计数可能随数学库变化。

[完整 CSV](evidence/sweep.csv) · [分方法最坏工况和边界统计](evidence/summary.json) · [三点先导实验](evidence/v0.csv) · [阶段记录](docs/iterations.md)

## 公开参照

- 实际查阅 EnergyPlus 8.8 工程手册的流体换热器模型，核对热容率、NTU 与逆流关联式。项目复现其中一个理想稳态构型。[EnergyPlus Engineering Reference](https://bigladdersoftware.com/epx/docs/8-8/engineering-reference/heat-exchangers.html#plant-loop-fluid-to-fluid-heat-exchanger)
- 查阅 ht 1.2.0 的有效度文档与 Python 源码，确认逆流分支采用分式和恰好相等时的极限。这里独立实现同一分式作为对照，未运行 ht 或评估它的其他构型。[ht 说明](https://ht.readthedocs.io/en/latest/ht.hx.html#ht.hx.effectiveness_from_NTU) · [ht 源码](https://ht.readthedocs.io/en/latest/_modules/ht/hx.html#effectiveness_from_NTU)
- 查阅 Python 数学库和十进制算术手册，核对小自变量的指数差与输入精确转换行为。项目另外检验指数差传播到整个换热器分式的效果。[math.expm1](https://docs.python.org/3/library/math.html#math.expm1) · [Decimal.from_float](https://docs.python.org/3/library/decimal.html#decimal.Decimal.from_float)

代码、生成数据和图均在本项目中制作。未复制外部数据或图。负责人为本批 P04，独立审查由批次负责人协调。
