# 方向平均的盲区 · Compass Resultant

359° 和 1° 都指向北。把这两个数相加再除以二，会得到指向南的 180°。另一组相差 180° 的读数则可能根本没有共同朝向。本实验让处理周期观测的研究者比较三种做法，查看每组样本的平均方向、误差及是否值得报告。

## 分析一组读数

在本目录运行以下命令。估计器、实验和验证仅依赖 Python 标准库，实验环境为 CPython 3.12.14 / Linux。

```sh
python compass.py estimate examples/seam.json
python compass.py estimate examples/opposing.json
python compass.py estimate --help
```

把自己的数据写成 `{"unit":"deg","angles":[358,2,0],"target":0}`，用文件路径替换上例的输入。管道输入可以用 `-` 代替文件名。`angles` 至少包含一个有限数，支持负角及多圈角。必填的 `unit` 为 `deg` 或 `rad`，可选的 `target` 与输入同单位。所有输出角度均以度为单位。单组分析可加 `--cutoff 0.35` 探索别的拒报线。

1. 先看 `decision`。`reported` 时读取 `reported_deg`。`below_cutoff` 和 `numerically_zero_resultant` 时报告角为 `null`。后者指平均向量长度小到浮点方向已不可分辨。
2. 读取合向量长度 `R` 和圆周方差 `circular_variance`。对每个读数取单位向量后求平均，`R` 是平均向量的长度，方差为 `1−R`。方向来自 `atan2`。约定是整圈 360°、北为 0°、顺时针读数，算法也适用于其他一致的零点和转向。
3. 用 `arithmetic_deg` 与 `circular_deg` 比较普通算术均值和无条件圆均值。明确提供参考方向才计算最短弧误差。单个读数也能得到 `R=1`，所以 R 衡量样本聚合程度，无法独立证明精度。

示例中 `seam.json` 的算术均值为 180°，圆均值和报告角均为 0°，R 为 0.99985。`opposing.json` 给出弧度输入，算出的无条件方向约为 91.39°，但 R 仅为 0.00193，策略拒报。合法拒报返回状态码 0，输入或文件错误返回 2。

## 复现实验

```sh
python compass.py study --out /tmp/compass-run
python verify.py
```

`study` 将覆盖指定目录中同名的 `trials.csv`、`grid.csv` 和 `summary.json`。`trials.csv` 提供 400 条按种子和组别配对的原始估计及误差。`grid.csv` 提供 124 个噪声和混合比例组合的统计结果，每格 100 次；`study.trials(zero_count, sigma_deg)` 可重建其中任意一格的逐次结果。空误差表示无总体目标或未报告。`summary.json` 记录主假设判断，未达到预设条件时实验命令返回 1。

对每个批次生成 60 个独立高斯角扰动，固定 100 个种子，在四组和估计方法之间复用同一噪声。V0 事先固定两种基准、5° 噪声、0.25 的报告阈值和三个成功条件：跨零误差的配对中位改善大于 30°，等量对跖组的拒报率至少 95%，两个单峰组各自的报告率至少 95%。角度先规范到 [0°,360°)，算术基准直接取均值。无条件圆均值在非零合向量上始终给出方向，选择性策略只报告 R 达标的样本。完整定义见 [预注册](PREREGISTRATION.md)。

| 0° / 180° 读数 | 算术误差中位数 | 圆均值误差中位数 | 报告数 / 100 | R 中位数 |
|---|---:|---:|---:|---:|
| 60 / 0（跨零） | 167.74° | 0.39° | 100 | 0.9964 |
| 0 / 60（内部） | 0.39° | 0.39° | 100 | 0.9964 |
| 30 / 30（等量对跖） | 无总体方向 | 无总体方向 | 0 | 0.0062 |
| 42 / 18（不等量对跖） | 168.10° | 1.02° | 100 | 0.3986 |

跨零组按种子计算的误差改善中位数为 167.48°。内部组为 −0.00010°，两种估计接近。等量对跖总体的一阶合向量为零，不能用任意一个分量充当方向真值。

![各噪声与固定混合比例下的报告率和报告子集误差](evidence/v1/coverage.png)

横轴为每批 60 个读数中来自 0° 分量的比例。上图为报告率，下图为已报告且真值有定义的角度误差中位数；没有可评分样本的位置留空。零噪声和 5° 噪声的报告率曲线重叠。5° 噪声下，从 37 个增加至 38 个 0° 读数，覆盖率从 0/100 升至 100/100。60° 噪声、37 个 0° 读数时，仅报告 7/100 个批次，报告子集的误差中位数为 39.97°，全部批次的无条件误差中位数为 25.17°。这个反例说明，R 门槛不能保证降低已报告方向的误差。60° 噪声的等量对跖组亦有 2/100 次报告。

## 依据与重现记录

2026-12-01 读取和执行以下三个 SciPy 1.17.0 接口，并对 400 个批次逐一核对。最大方向差 1.65×10⁻¹¹°，方差差 2.22×10⁻¹⁶，R 差 4.44×10⁻¹⁶。三项参考来自同一个软件包，可检验实现一致性。对导航用户有帮助是基于这些现象的推论，本研究没有实地使用数据。

| 实际参考 | 已核对的能力 | 本项目关注的额外问题 |
|---|---|---|
| [SciPy `circmean`](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.circmean.html) | 平均复向量的幅角 | 跨零时与普通均值偏差有多大，什么时候拒报 |
| [SciPy `circvar`](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.circvar.html) | 方差等于 1−R | 指定阈值对应哪些覆盖率和条件误差 |
| [SciPy `directional_stats`](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.directional_stats.html) | 单位向量的方向与平均合长度 | 面向度数/弧度的报告策略及对跖冲突 |

原始示例及所有模拟数据为本项目合成。估计器独立使用标准库实现。SciPy、NumPy 仅用于外部数值复核，均为 BSD 风格许可证。可选作图使用 Matplotlib（PSF 风格许可证）。

| 阶段 | 目标与改变 | 执行证据 | 余留问题 |
|---|---|---|---|
| V0 | 先登记判伪条件，再运行独立复数域探针 | `python evidence/v0_probe.py`，[逐次 CSV](evidence/v0_trials.csv)、[原始输出](evidence/v0_output.txt) | 固定了分量个数，尚未探测宽噪声 |
| V1 | 输入校验、单位转换、两项基准、研究 CLI、固定组成噪声网格 | `python verify.py`，[验证日志](evidence/verify.txt)、[主结果](evidence/v1/summary.json)、[逐次结果](evidence/v1/trials.csv)、[网格](evidence/v1/grid.csv) | 相邻读数、自差偏置、未知混合比下的实际决策仍待独立评估 |

可选命令 `python check_references.py` 重跑 SciPy / NumPy 对照，见 [输出](evidence/refs_output.txt)。`python figure.py` 用 Matplotlib 重新绘图。标准验证在临时目录重跑研究命令，比较已存结果，并核对独立 V0 探针。逐字节复制检验的参考环境为上述 Linux/Python 版本，平台数学库可能影响末位小数。

不同批次的固定组成排除了分量数本身的抽样波动。100 个种子的经验百分比及 R 不能分别当成总体保证或置信度。周期误差忽略磁偏角和系统误差。对只有轴向、正反等价的数据应先明确轴向目标；本实验的目标始终是有向角的一阶合向量。

## Independent review and post-review cohorts

V2 corrects the three numerical cases reported in [independent reviews](reviews/). Integer degree inputs are reduced exactly before conversion. Large radian inputs take the accurate trigonometric argument-reduction path. The cutoff uses an explicit roundoff allowance for mathematically equal boundary cases. Tests check 360 rotations of the boundary, nearby values on both sides, very large integers and high-precision direction references. Historical V1 evidence is retained. Current registered-study output lives under [evidence/v2](evidence/v2/).

V3 varies sample composition instead of fixing the number of readings on either side of an antipodal mixture. All 48,000 trials and the noiseless binomial checks can be regenerated with `python compass.py membership --out /tmp/compass-membership`. At n=60 and 5° noise, 0/1,500 fixed-count balanced batches reported a direction, compared with 88/1,500 when membership was independently sampled. The balanced parent has no population direction, so these cells report frequencies and Wilson intervals without a direction-error target. The original fixed-cohort hypothesis remains supported within its registered range. [Protocol](V3_PROTOCOL.md) · [32-cell results](evidence/v3/membership_summary.csv) · [Per-batch data](evidence/v3/membership_trials.csv.gz)
