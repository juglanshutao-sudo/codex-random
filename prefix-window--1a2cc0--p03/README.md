# 前缀之外的载波 · Prefix Window

将 OFDM 接收窗移早一个采样，可能只会改变各子载波的相位，也可能开始接收上一符号。这个离线实验把三个独立 QPSK 符号串行发送，逐个起点比较实际接收窗和当前符号的理想周期延拓。可更改前缀、复数多径抽头、窗口偏移与载波频偏，检查误差出现在哪些载波。

![32 个子载波实验。左图的绿色区间在零频偏下可完全校正；右图比较提前一步时回波幅值对均衡前后误差的影响。](evidence/v1/window-response.png)

## 运行一次测量

使用 Python 3.12。在已安装 NumPy 的环境中可直接运行单窗测量。完整实验另需 Matplotlib；复现实测环境可在虚拟环境中运行 `python -m pip install -r requirements.txt`。从本项目目录执行以下命令。测量在本机运行，输入数据由整数种子生成。

```sh
python experiment.py measure --channel strong --cp 8 --offset -5 --seed 7 --carriers carriers.csv
python experiment.py measure --channel strong --cp 8 --offset -4 --seed 7
```

第一条命令在 32 个子载波、延迟 0 与 4 的双径信道中，比允许的最早起点再提前一格。实际时移校正 EVM 为 0.34045，即 34.045%。向后移回一格，校正值回到浮点误差量级。打开生成的 CSV 可逐载波核对期望符号、实测复频谱、理想周期频谱、频响及误差。项目附有相同输入生成的 [JSON 结果](examples/measurement.json) 和 [逐载波 CSV](examples/carriers.csv)。

扫描自定义信道时，重复给出 `--tap 延迟:复增益`。负的窗偏移表示提前。这里的三个抽头从第 1 个采样开始，允许起点为 −1、0、1。

```sh
python experiment.py sweep --tap 1:0.8+0.1j --tap 3:0.2-0.25j --tap 6:0.12 --cp 7 --seed 997 --span -3 3 --out holdout.csv
python experiment.py measure --channel null --cp 8 --offset 0 --cfo 0.25
```

[留出信道扫描结果](examples/holdout-sweep.csv)。内置 `flat` 为直达径，`delay` 为延迟 4 的单位抽头。其余为直达加延迟 4 的回波，`weak`、`strong`、`deep`、`null` 的回波增益分别为 0.20、0.75、0.99、1。可设 `--n` 为 2 至 1,024，前缀为 0 至 N，抽头延迟小于 N，频偏为 ±0.5 个子载波间隔以内。超出三符号输入的窗口会报告实际可取区间。

## 如何解释输出

设前缀长度为 C，有效 FFT 长度为 N。δ 从发射端中间符号有效载荷的第一时域采样算起，晚取为正。抽头延迟的最小、最大值为 a、b。在每个非零抽头上，窗口相对目标符号的全部发送采样需要落在 [−C,N−1]，因此保证只接收当前符号的起点为 **b−C ≤ δ ≤ a**。当下界大于上界，起点数为零。两端点相等时仍有一个位置。频偏 ε 相对载波间隔归一化，复指数的相位从整条发送流首个采样起算。

| 字段 | 计算与用途 |
| --- | --- |
| `safe_lo / safe_hi / safe_nominal` | 相邻符号不会进入窗口的几何条件。非零频偏仍会使子载波混合。 |
| `evm_raw` | 对实测 FFT 按 H[k] 单抽头均衡，与目标 X[k] 比较。 |
| `evm_timing` | 在已知 H 上额外消除窗口平移相位 exp(+j2πkδ/N)。 |
| `evm_timing_center` | 再消除窗口时刻 start+(N−1)/2 上已知的振荡器相位。仍包括载波泄漏和可能的边界串扰。 |
| `evm_oracle` | 在 FFT 前逐采样准确去除已知频偏，再做信道和时间校正。用于对照。 |
| `boundary_residual` | 实测频谱与加入同一频偏的周期理想谱之差，以理想谱的二范数归一化。分母包含全部载波。 |
| `total_residual` | 实测谱与零频偏、同一平移的理想谱之差，采用同样归一方式。 |
| `usable_bins / masked_bins` | 满足 abs(H) > 10⁻⁹ max(abs(H)) 的子载波参与均衡。其余索引另列，CSV 均衡结果留空。 |

EVM 原始值均为无量纲幅值比，定义为 ‖估计−目标‖₂ / ‖目标‖₂，仅在可均衡子载波上计算。乘 100 得百分数。图中 20 log₁₀(EVM) 采用 dB 并将显示下限设在 −100 dB。若理想输入在所有参与载波上能量都为零，该归一量无定义，API 返回 None。图左为回波幅值 0.75，四个种子的中位数。图右为提前一格、零频偏，误差棒覆盖这四个种子的范围。

### 自定义深凹信道

零迫均衡的分母可能非常小。读 `h_min_abs` 看所有频点的最小幅值，`h_min_retained_abs` 和 `retained_condition` 看实际参与均衡的最小幅值及峰谷比。`mask_abs_threshold` 为本次的绝对屏蔽线，`computed_zero_bins` 和 `masked_nonzero_bins` 分别列出计算结果恰为零、计算结果非零但低于或等于屏蔽线的频点。对任意复信道，计算为零和数学真零的关系需用抽头独立验证。

```sh
python experiment.py measure --tap 0:1 --tap 4:0.999999997 --cp 8 --offset -3 --seed 7
python notch.py --out new-notches
```

该安全窗保留 32 个载波，条件数 6.67×10⁸。虽然全部频谱的边界残差为 7.15×10⁻¹⁶，均衡后 EVM 达 1.54×10⁻⁸。回波改为 0.999999999 时，4 个数值非零的载波进入掩码，剩余 28 个的 EVM 为 7.38×10⁻¹⁶。原预注册的 10⁻¹⁰ EVM 判据限于六个主矩阵信道。其他信道应联读几何条件、全谱残差、分母及条件数。[复现实例](examples/ill-conditioned.json) · [V2 阈值实验与复验结果](evidence/v2/READOUT.md)

## 重现实验与读取数据

```sh
python evidence/v0/check.py
python verify.py
python experiment.py study --out reproduced
python -c "import csv,gzip; f=gzip.open('reproduced/windows.csv.gz','rt'); print(next(csv.DictReader(f)))"
```

固定实验遍历 6 个信道、4 个前缀、17 个起点、3 个频偏、4 个种子。保留所有 4,896 行。输出目录中同名实验文件会覆盖，请为自己的实验指定新目录。Python 与依赖版本记录在结果摘要和 requirements.txt 中。

| 原始材料 | 用法 |
| --- | --- |
| [全部窗口](evidence/v1/windows.csv.gz) | 每行带输入、标量测量和按频率索引顺序记录的 JSON 数组 `per_bin_timing_abs_error`，其中 null 表示屏蔽。抽头字段为 [延迟,实部,虚部] 数组。 |
| [分组结果](evidence/v1/by_condition.csv.gz) | 每个条件的四种子最小值、中位数和最大值，共 1,224 行。 |
| [基向量见证](evidence/v1/basis_witness.csv) | 遍历三个符号所有时域标准基向量，记录实际映射与周期映射间的最大元素差，覆盖 408 个几何条件。 |
| [留出信道](evidence/v1/complex_holdout.csv) | 复增益、首径延迟 1，最迟到达为 6，前缀 7，固定种子 997，零频偏。 |
| [判据与单音真值](evidence/v1/summary.json) | 原始观测、解析泄漏功率、软件版本、阈值和核对计数。 |
| [实验预注册](PREREGISTRATION.md) | 研究来源、固定矩阵、基线、失败条件及适用范围。 |

## 带噪均衡对照

用同一条连续噪声流比较零迫与正则化接收。每次输出保留载波 MSE、含被擦除载波的全载波 MSE，以及偏差、边界差、噪声和有符号交叉功率。这里的 `--snr-db` 是单位符号能量与 FFT 后每载波噪声方差的比值，实际接收信噪比仍取决于抽头。

```sh
python noise.py compare --channel deep --cp 8 --offset -4 --snr-db 25 --seed 7 --draw 0
python noise.py study --out noisy-results
python verify_noise.py
```

在深凹信道的安全端点，25 dB 下 256 个配对实现的均值从零迫 MSE 4.051 降至正则化 MSE 0.122。把窗提前一格，两者升至 50.722 和 0.170。该越界窗提高到 40 dB 时，按噪声方差设置的正则化减弱，边界干扰使正则化 MSE 达到 11.449。[单次完整分解](examples/paired-noise.json) · [原始研究与图](evidence/v3/READOUT.md)

![深凹信道在安全端点和提前一步时两种均衡器的均方误差。](evidence/v3/noise-frontier.png)

## 无噪声主矩阵的观察结果

在声明的无噪声模型和实验范围内，数据支持预设窗口条件。240 个零频偏安全观测中，时移校正 EVM 最大为 6.41×10⁻¹⁵。几何基向量见证的 408 个条件中，边界预测与映射逐项一致。前缀 8、延迟 0 和 4 时可取 5 个起点；当两径的前缀只有 2 时没有保证可用的起点。

- 相同位置 δ=−5、前缀 8、零频偏，回波增益由 0.20 增至 0.75 和 0.99 时，均衡前边界残差中位数分别为 3.66%、11.21%、13.14%；均衡后 EVM 为 3.81%、23.42%、654.14%。深凹会显著放大单抽头零迫均衡的误差。严格零陷条件屏蔽 4、12、20、28，参与载波集合发生变化。
- 回波增益 0.75 的同一个提前窗口上，四个种子的均衡 EVM 从 4.75% 到 34.04%。另造的三个符号都只发相同 DC，12 个越界位置的边界残差均为零。窗口界限描述对任意输入的保证。
- 在平坦信道的安全窗中，只发载波 3，ε 为 0.05、0.25 时，泄漏到其他载波的功率占比分别为 0.8190%、18.9268%，与有限几何级数的差小于 1.2×10⁻¹⁶。精确去频偏的时域对照在主矩阵所有安全位置上恢复到 9.16×10⁻¹⁵ 以内。

参考的教材提供循环卷积真值，论文提供时偏与频偏模型，GNU Radio 实现提供 CP 复制次序。本项目输出可复核的窗口边界和误差归因。信道、时间偏移与频偏在诊断中精确已知，主矩阵设噪声为零，单独的带噪试验使用复白高斯样本；两者均假设整数时延、固定采样时钟、零滚降与已知同步参数，不推断误码率及实机同步性能。[教材 §3.4](https://web.stanford.edu/~dntse/Chapters_PDF/Fundamentals_Wireless_Communication_chapter3.pdf) · [van de Beek 等，1997](https://ltu.diva-portal.org/smash/get/diva2%3A989074/FULLTEXT01) · [GNU Radio 实现](https://raw.githubusercontent.com/gnuradio/gnuradio/maint-3.10/gr-digital/lib/ofdm_cyclic_prefixer_impl.cc)

原始代码、图表与合成数据由本项目生成。引用材料仅作方法参照。依赖为 NumPy 和 Matplotlib；项目目录内未分发第三方包。各阶段的实际改动和验证见 [阶段记录](STAGES.md)。

自定义极小增益可能使零迫误差方差超出双精度表示范围。例如 `python -B noise.py compare --tap 0:1e-80 --offset 0 --snr-db 25` 会保留有限的 MSE，并将超范围的 `conditional_variance` 置为 `null`，附 `conditional_variance_status=exceeds_float64_range`。中间乘方超范围但归一化结果可表示时，工具会重新计算并给出有限值。
