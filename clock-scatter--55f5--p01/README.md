# ClockScatter · 时钟稳定度的估计精度

<!-- batch-55f5-release -->
**V3 已验收。** 28,672 条模拟记录。白噪声 m=8 的方差比为 0.444，解析值为 0.464。[已复验源码 b6dbec4](https://github.com/juglanshutao-sudo/codex-random/tree/b6dbec44326d9898681db06f00b85aa5c6aea4e3/clock-scatter--55f5--p01) · [methods 审查](../_lab/batches/20261201-55f5acddbf/reviews/P01-methods.md) · [replica 审查](../_lab/batches/20261201-55f5acddbf/reviews/P01-replica.md) · [scholar 审查](../_lab/batches/20261201-55f5acddbf/reviews/P01-scholar.md) · [批次交付报告](../_lab/batches/20261201-55f5acddbf/report.md)
<!-- /batch-55f5-release -->

给定同一条振荡器分数频率记录，重复利用重叠窗口能把 Allan 方差估计的波动降低多少？本项目用 512 条配对仿真记录比较两个估计量，也提供可以读取个人 CSV 记录的命令。主指标是多次重复测量所得 **Allan 方差估计量的方差**。窗口个数、单条记录的 Allan 方差和 Allan 偏差均单列。

在预先指定的白频率噪声、每组 8 个样本条件下，重叠方法的跨记录方差为 0.000703，对齐方法为 0.001585，比值 **0.444**。两者用了完全相同的 256 个样本。该比值依赖噪声模型和平均时长，例如在随机游走、每组 64 个样本时，实测比值超过 1。

![左图比较估计量方差比的精确模型曲线和模拟观测点。右图比较重叠项数量和两种模型的有效自由度。](evidence/study.png)

## 分析一条记录

使用 Python 3.10 或更新版本，只需要标准库。在本目录运行以下示例。

```sh
python -B clockscatter.py analyze examples/frequency.csv --period 0.25 --m 1 2 8
```

CSV 的表头为 `index,y`。索引从 0 连续递增，每行表示一个等时长采样间隔。第二列为无量纲分数频率，例如 `1e-9`。缺测值写成 `NA` 或留空，并保留该行。输入为频率偏移量 Hz 时，先用标称频率将其归一化。采样间隔以秒为单位。每个平均因子 m 对应 τ = m × 采样间隔。

输出示例中，τ=0.5 s 时，重叠方法有 3/7 个有效项，Allan 方差约为 7.08×10⁻¹⁹。对齐方法有 2/4 个有效项，方差为 10⁻¹⁸。τ=2 s 时两种方法均缺少所需数据，`avar` 和 `adev` 列留空。`adev` 是 `avar` 的平方根。若需处理多个尺度，也可以导入以下接口。

```python
from clockscatter import Trace
trace = Trace([1.0, 2.0, 4.0, 8.0, 16.0, 32.0])
print(trace.estimate(2, "overlap"))   # Estimate(avar=70.875, valid=3, candidates=3)
print(trace.estimate(2, "aligned"))   # Estimate(avar=86.0625, valid=2, candidates=2)
```

## 窗口数与有效自由度

完整白噪声记录在 m=8 时有 241 个重叠项、31 个对齐项。由高斯四阶矩计算的有效自由度分别为 **45.06、20.89**，对应的精确估计量方差比为 **0.4636**。随机游走在 m=64 时有 129 个重叠项、3 个对齐项，此时两者的有效自由度只有 2.25、2.77。精确方差比为 **1.2311**，与仿真观察到的反转方向一致。这项额外分析在预注册实验之后完成。

下面的命令根据 CSV 的记录长度与缺测位置，计算给定模型的精确期望、跨记录方差和有效自由度。观测值的大小不参与这个模型计算。`white` 假定独立单位高斯频率噪声，`walk` 假定每个时间步增加一个独立单位高斯频率增量。如果创新标准差为 s，输出的期望乘以 s²、估计量方差乘以 s⁴，有效自由度不变。有效自由度只匹配前两阶矩，精确区间还取决于整个二次型分布。[推导、公式及适用条件](docs/finite-gaussian.md) · [全部 56 个条件的模型对照](evidence/theory.csv)

```sh
python -B clockscatter.py theory examples/frequency.csv --period 0.25 --model white --m 1 2 8
python -B theory.py evidence/frozen/summary.csv > /tmp/clockscatter-theory.csv
diff evidence/theory.csv /tmp/clockscatter-theory.csv
```

## 复现实验

```sh
python -B -m unittest -v
python -B clockscatter.py experiment /tmp/clockscatter-run
diff -r evidence/frozen /tmp/clockscatter-run
```

使用新建或空的输出目录。归档在 CPython 3.12.14 上生成。不同 Python、数学库或压缩库版本可能产生末位或压缩字节差异，可解压后逐项比较。制图另外需要 Matplotlib；已渲染的图片可直接查看。

```sh
python chart.py evidence/frozen/summary.csv /tmp/clockscatter-study.png --moments evidence/theory.csv
```

每次实验将相同一组独立创新量用于白噪声、随机游走、加常数偏置和周期性缺测这四种情形。每条记录、每个平均因子都跑两种估计器。有效项是相邻两组各 m 个样本的均值差平方除以 2；重叠方法起点每次移动 1 个样本，对齐方法移动 m 个样本。两种方法的相邻项都可能共享观测值。程序保留原始索引，只要一项跨越缺测点，就放弃该项。

| 预注册判据 | 实测结果 |
| --- | --- |
| 白频率噪声、m=8 的方差比 ≤0.75 | 0.443761，达到阈值 |
| 两个完整噪声模型、两种方法、m=1/8/32 的平均值偏差 ≤5% | 12/12 达到阈值。最差为白噪声 m=32 对齐方法，绝对相对偏差 2.30% |
| 周期缺测在 m=16 时重叠方法保留更多项，在 m=32 时两者都耗尽 | 每条记录分别为 73 与 5 项；m=32 均为 0 项 |
| 白噪声加 1000 常数后，各估计的绝对变化 ≤10⁻¹⁰ | 最大变化 1.44×10⁻¹⁴ |

全部 28,672 行仿真结果均保留，含无可用窗口的行。汇总表给出的标准误是独立记录之间的 Monte Carlo 均值标准误。异方差、闪烁噪声、观测值相关的失联和不等间隔采样超出实验范围。用户输入中的线性漂移会计入稳定度结果；以斜率 b 每样本递增时，方差为 (mb)²/2。将二进制浮点数转换到共同整数尺度后，程序通过前缀和精确计算各窗口差及其平方之和，最后一步才舍入为浮点数。每个尺度需要 O(N) 次整数算术操作，整数的位数取决于输入范围。最终方差超出浮点范围时提示缩放，低于最小可表示量时按浮点规则舍入。

- [冻结的方法、解析真值与否定条件](docs/protocol.md) · [NIST 公式编号定位勘误](docs/errata.md)
- [逐条实验结果（gzip CSV）](evidence/frozen/replicates.csv.gz) · [每个条件的均值、偏差与方差](evidence/frozen/summary.csv) · [机器可读判定](evidence/frozen/decisions.json)
- [设计及手算例](docs/design.md) · [各阶段实测记录](docs/iterations.md)

## 参照、差距与来源

- 查阅 NIST SP 1065 第 5.2 节的频率域公式与重叠样本说明，按公式 (10) 核对末项和分母。手册还涉及多种噪声类型、方差族及置信区间，本实验聚焦两种起点间隔的有限记录表现。[NIST Handbook of Frequency Stability Analysis](https://tf.nist.gov/general/pdf/2220.pdf)
- 查阅 AllanTools 文档与源码，其常规与重叠算法分别使用步长 m 和 1。该工具也支持相位数据和多种统计量。这里直接接收频率数据，保留每条模拟记录的结果，并用独立的相位二阶差分公式做自动交叉检查。[AllanTools API](https://allantools.readthedocs.io/en/latest/functions.html) · [源码](https://github.com/aewallin/allantools/blob/master/allantools/allantools.py)
- 查阅 Riley 对 Stable32 实际缺测处理的分析。隐式相位转换或插值可能改变稳定度；本实现直接筛选频率域中的完整项。Stable32 的时间戳整理、漂移拟合和多种缺测处理未在此实验中比较。[Gaps, Outliers, Dead Time, and Uneven Spacing](https://www.wriley.com/Gaps.htm)

本项目由批次 P01 负责人开发。代码、仿真、样例和图由本项目编写或生成。上述文档仅作方法参照，未引入外部源码或测量数据；绘图使用外部 Matplotlib 软件包。无真实仪器测量。

## 原创软件许可

下列 MIT 许可适用于本项目原创源码与配套软件文档。

```text
MIT License

Copyright (c) 2026 ClockScatter contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
