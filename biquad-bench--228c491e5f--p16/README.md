# Biquad Bench · 二阶定点滤波器核查台

为把浮点 SOS 系数移入有限字长实现的 DSP 开发者逐样本核对极点、频响和状态。工具读取一组级联二阶节与整数输入码，输出舍入后的系数、发生溢出的样本和节号，以及断开输入后完整状态是否静止或重复。

## 从一个故障开始

在本目录使用 Python 3.10+。CLI 仅依赖标准库，已在 Python 3.12.14 验证。

```sh
python3 -B bench.py examples/crossover.json
python3 -B bench.py examples/residual.json --json > report.json
python3 -B -m unittest discover -s tests -v
```

第一个样例将一个低通节和 1.5 倍增益串联。输入从 0 跳到 0.875，再反向跳变。两个定点节的线性极点都在单位圆内，第 4 个样本（从 0 起算）的第二节仍会饱和；全程共 14 次状态溢出。将样例的 `overflow` 改为 `wrap` 可复查同一输入的回绕轨迹。第二个样例以 +1 和 −1 LSB 初始化输出历史；零输入两步后回到原状态，输出循环为 −1、+1 LSB。[级联样例](examples/crossover.json) · [残振样例](examples/residual.json)

## 填写输入

| 字段 | 单位及约定 |
| --- | --- |
| `sos` | 1–8 个节，每行依次是 b₀、b₁、b₂、a₀、a₁、a₂。除以非零 a₀ 后存储五个系数，反馈项在求和时取负号。 |
| `coeff_format`、`state_format` | 各为 [总位数, 小数位数]。采用二进制补码，总位数 2–32，小数位数 0 至总位数减 1。实值为整数码除以 2 的小数位数次幂。各节共用格式。 |
| `input_codes` | 有限时域输入，最多 4096 个状态格式的整型码。空数组直接从初态开始尾段。 |
| `initial_state_codes` | 可选。每节使用一组 [前一输入, 前二输入, 前一输出, 前二输出] 整型码。默认全零。 |
| `rounding` | 默认 `nearest_even`；恰好半码时取偶数。亦可取 `toward_zero` 或 `floor`。 |
| `overflow` | 默认 `saturate`；`wrap` 按总位数取补码回绕。系数量化和各节状态写回均使用此策略。 |
| `accumulator_bits` | 可选，2–80。每次加一个有符号乘积后按该位宽饱和或回绕。默认使用无界精确整数累加器。 |
| `census` | 可选布尔值。设为 true 时另外穷举单节、状态总位宽最多 6 位、两个输入历史为零的所有输出历史。 |
| `zero_budget` | 尾段最多试验的零输入步数，0–4096，默认 256。 |
| `response_intervals` | DC 至 Nyquist 的等距区间数，1–2048，默认 64。 |

输入形如 `-` 时从标准输入读取。错误信息在标准错误流给出，退出状态为 2。输入上限 1 Mi 字符，系数十进制最多 100 位有效数字，调整指数绝对值最多 100；归一化后绝对值至多 10¹²。

## 对照报告

归一化与定点系数舍入使用精确有理数。按 DF1 顺序将整数乘积相加，默认累加器精确无界；每节输出一次舍入与限幅，下游节接收该整数码。浮点基线使用相同的输入实值和等价的 DF1 历史。JSON 的 `trace` 保留输入、理想输出、实际码以及每节累加器和更新后的四个延迟码，可逐步手算首个偏离位置。超出双精度范围的参考输出写为 null。

`events.rail` 包括恰好到达上、下边界的结果；`events.state_overflow` 只列舍入后越界的样本。`sections[].coeff_overflow` 列出量化越界的系数名。极点稳定性用实系数二阶 Jury 严格不等式判定。频响曲线计算原系数和量化系数的线性传递函数增益，频率单位为 cycles/sample，增益为线性幅值。DC、四分之一采样率和 Nyquist 频点用精确三角值及精确系数计算复分子、分母。其余频点先由双精度三角函数给出网格角，再以有理数求值。分母模长小于或等于 10⁻¹⁴ 乘以系数尺度的点记为 null。峰值误差取已解析的离散频率点，栅格间可能出现更高峰值。

`tail.start` 为进入零输入阶段后的步数，`period` 为整条级联完整延迟状态的周期。全零态得到 `rest`；首次完整状态重现得到 `cycle`，其中 `output_persists` 指明最终输出是否含非零码。预算用尽得到 `budget`。结论只适用于这个初态、当前算术和输入历史。

近极点时，微小的系数差异也可改变结论。执行 `python3 -B bench.py examples/notch-at-dc.json --json`。DC 原系数的分子、分母分别为 10⁻¹⁶ 和 10⁻¹³，增益为 0.001；定点分母在此恰为零，对应增益为 null。[审查反例](examples/notch-at-dc.json) · [修正后轨迹](evidence/v2-notch.json)

## 两个进一步核查

**累加器余量。** 考察一阶差分节，连续两次输入同为 12 码。本步的两个乘积为 +192、−192。在无界累加器下总和为 0；八位累加器逐项饱和先把 +192 写成 +127，最终得到 −65，舍入输出 −4 码。执行以下命令可从第一个样本读出 `wide_sum`、`accumulator` 和 `mac_overflows`。乘积始终以完整精度计算，按 b₀、b₁、b₂、−a₁、−a₂ 的固定顺序加入，使用的物理缩放为系数和状态小数位数之和。[累加器样例](examples/headroom.json)

```sh
python3 -B bench.py examples/headroom.json --json
python3 -B bench.py examples/basins.json
python3 -B evidence/crosscheck.py
```

**初态覆盖。** 第二条命令穷举五位状态的 1,024 组 (y₁,y₂)。有 43 组收敛到静止，82 组进入 ±1 码二周期，899 组进入 ±2 码二周期，最长暂态 10 步。每个状态只有一个零输入后继，分类沿后继寻找重访状态并复用已归类路径。穷举固定 x₁=x₂=0，不依赖给定驱动段或 `zero_budget`，结论覆盖所列子空间。[穷举样例](examples/basins.json) · [原始结果](evidence/v3-basins.txt)

逐样本报告还含量化系数的线性输出 `quantized_linear_output_real`。它与 `ideal_output_real` 的差异来自系数量化；它与 `output_real` 的差异同时反映状态舍入和有限算术。第三条命令需要 SciPy 1.17.0、NumPy 2.3.5（验证环境）。该脚本独立实现有理数舍入并逐一对照 393,216 个整数状态转移；两条线性输出与 SciPy sosfilt 的最大绝对误差为 2.22×10⁻¹⁶。[对标脚本](evidence/crosscheck.py) · [完整读数](evidence/v3-crosscheck.txt)

## 参照、复现与来源

- Arm 的定点 DF1 实现给出反馈符号、系数缩放和累加器的具体约定。此处使用显式 SOS 分母号和自定义定点模型，硬件指令一致性须另行测试。[CMSIS-DSP DF1](https://arm-software.github.io/CMSIS-DSP/main/group__BiquadCascadeDF1.html)
- SciPy 的 sosfilt 采用转置直接型 II，零状态下的对照对象是级联输入输出。不同结构的非零历史需转换。[SciPy sosfilt](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.sosfilt.html)
- MathWorks 的 limitcycle 使用初始条件和迭代预算检测零输入残振。本工具对每次复现保留可回放的完全状态，输出结论随初始条件和算术策略变化。[MathWorks limitcycle](https://www.mathworks.com/help/dsp/ref/limitcycle.html)

本目录代码与样例为原创；链接指向公开参考资料，未分发外部滤波器实现。Linux 终端、Python 标准库 unittest 用于开发验证。[阶段记录与原始输出](evidence/stages.md)

[本批来源与使用条件](../_lab/batches/20261201-228c491e5f/sources.md) · [独立审查](reviews/README.md)
