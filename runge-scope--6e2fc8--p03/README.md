# 端点勘测 · Runge Scope

在等距节点上，Runge 函数从 17 个样本加到 33 个时，三阶 Floater–Hormann 插值的边缘误差从 0.01006 降至 0.00006247，全局多项式的误差却从 14.39 升至 5059。若把同样 33 个节点重新排成两端密集的 Chebyshev–Lobatto 布局，全局多项式的边缘误差降至 0.0004755。三组数字均取自同一个 1001 点网格。

![等距和端点聚集布局下的边缘误差与扰动放大率](preview.png)

实线圆点为等距节点，虚线方点为 Lobatto 节点。纵轴采用对数刻度。绘图源数据取自下方 CSV，安装 Matplotlib 后可运行 `python render_figure.py evidence/benchmark figure.png`。

## 复现

Python 3.10+，主实验仅用标准库，已测版本 3.12.14。在项目目录运行，`--out` 取一个新目录名。

```sh
python runge_scope.py --out my-results
python -m unittest -v test_scope.py
python v0_probe.py
```

改变局部次数、节点数和噪声幅值，可重演同一测量流程。

```sh
python runge_scope.py --functions cusp wave --nodes 16 17 33 --degree 1 --noise 0.001 --seeds 5 8 --layouts uniform --grid 2001 --out cusp-wave
```

如需与 SciPy 逐点评估相同输入，安装 SciPy 1.17.0、NumPy 2.3.5 后运行 `python compare_scipy.py`。默认实验、测试及十进制参照不需要这些依赖。

## 阅读结果

| 33 个节点的 Runge 函数 | 干净边缘最大误差 | 边缘最坏扰动放大系数 | 种子 7 实际放大系数 |
| --- | ---: | ---: | ---: |
| 等距 · FH(3) | 6.2473×10⁻⁵ | 5.2862 | 1.2670 |
| 等距 · 全局多项式 | 5058.96 | 2.4309×10⁷ | 1.4220×10⁶ |
| 等距 · 分段线性 | 1.9285×10⁻⁴ | 1 | 0.8900 |
| Lobatto · FH(3) | 9.1677×10⁻⁵ | 17.6559 | 4.6134 |
| Lobatto · 全局多项式 | 4.7554×10⁻⁴ | 2.8371 | 1.2067 |
| Lobatto · 分段线性 | 2.0270×10⁻⁴ | 1 | 0.9213 |

**假设与反例。** 在声明范围内，数据支持 Runge 函数的 17→33 节点假设，端点聚集也显著改善该函数的全局多项式基线。把三阶有理式推广为普遍赢家的假设被反驳。在 33 个等距节点上，折点对齐节点的 `abs(x)` 经线性插值在整张网格上误差为零，FH(3) 的全域误差为 0.01187；等距节点上的平滑波 `sin(8x+0.4)` 则让全局多项式的边缘误差达到 9.9×10⁻¹⁰，低于 FH(3) 的 0.00102。前一个多项式数值与其浮点求值偏差接近，不能据此估计真实收敛阶。9 个等距节点时，Runge 函数的边缘误差也是线性基线更小。

**最坏扰动。** `witness.csv` 的 `signs` 字符按节点坐标升序编码 ±1。在报告的 `x` 将各个基函数值的符号作为节点扰动，响应恰为基函数绝对值之和。对任意无穷范数为 1 的扰动，三角不等式给出同一个点的上限。按测试网格取最大量化网格上的最坏放大。`decimal_attained` 用另一套公式和 70 位十进制重算证书。随机测量按输入的实际浮点改变量归一化，默认三个种子逐行保留。

## 数据入口

- [干净误差](evidence/benchmark/clean.csv) 包含每组的边缘峰值、位置、内部和全域峰值。在边缘峰值处用精确转换的浮点节点及观测值作十进制参照，`evaluation_gap` 只衡量该处的求值差。
- [噪声响应](evidence/benchmark/noise.csv) 同时保留实现扰动幅度、边缘响应和归一化放大率，以及直接重建含噪观测得到的总误差。零扰动的放大率为空。
- [条件数证书](evidence/benchmark/witness.csv)、[逐点重建与真值](evidence/benchmark/profiles.csv.gz)、[节点、观测与实际增量](evidence/benchmark/samples.csv) 和[运行参数](evidence/benchmark/run.json) 可交叉核对每条结论。
- [设计、假设及文献对照](docs/protocol.md)、[有理数探针](evidence/v0.txt)、[测试输出](evidence/v1-tests.txt)、[SciPy 数值对标](evidence/scipy.txt)。

## 范围

项目只比较 [-1,1] 上四个明确定义的实值函数和两类节点布局。CLI 开放 3–49 个节点以及 33–8193 个测试点。边缘为 |x|≥0.8；测试网格包含两端。最大值与种子统计均为有限样本量。三次扰动不足以推断噪声的分位数。`affine` 控制函数 0.25+0.5x 可揭示精确再现与有限精度求值的差别。以上结果用于比较采样与插值机制。
