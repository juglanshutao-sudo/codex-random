# 洪峰演算中先出现的负流量

对同一个固定参数河段，设传播时间 K = 4 h、入流权重 X = 0.25。上游只有一个幅值为 1 m³/s 的采样点，其余时刻入流为零。如果每小时计算一次，下游在第 1 步报出 −0.143 m³/s。如果每 8 小时计算一次，下游在第 3 步报出 −0.093 m³/s。两次计算都满足梯形水量平衡。

![两个单位采样脉冲。左图步长 1 h，物理时间 1 h 时计算和连续解都为负。右图步长 8 h，物理时间 24 h 时计算为负而连续解为正。](evidence/pulse.png)

横轴以各自的步长为单位。虚线是分段线性入流，绿线是同一蓄泄方程的连续解，蓝点是离散演算结果，连线帮助追踪采样次序。两个单位采样脉冲的历时和总体积不同。下文的三角洪峰实验则保持入流历时和体积相同。

## 运行一次

在本项目目录执行。模型、命令行、测试和原始表只依赖 Python 3.10+ 标准库。

```sh
python -B pulse.py examples/pulse-8h.csv --k 4 --x 0.25 --out pulse-output.csv
```

终端 JSON 的 `first_negative_step` 为 3。打开 `pulse-output.csv`，第 3 步（24 h）的上游入流为 0，离散出流为 −0.09329446 m³/s，解析出流为 +0.03008151 m³/s。此刻离散蓄量为 −1007.58 m³，单步水量余差约 −9.1 × 10⁻¹³ m³。负蓄量和负出流都是该次演算失去物理意义的证据。

要复算手册的实测事件，可直接运行 `python -B benchmark.py rerun`。图表和源数据见 [HEC‑1 算例](#hec1-benchmark)。

换上 [三角洪峰输入](examples/triangle-2h.csv) 可查看峰值与峰时：

```sh
python -B pulse.py examples/triangle-2h.csv --k 4 --x 0.25 --out triangle-output.csv
```

自备 CSV 须使用 `time_h,in_m3_s` 两列表头。从 0 h 开始，时刻严格递增且等间隔，程序从前两行推断步长。流量为有限非负数，首尾为零，初始出流和蓄量均为零。K 以小时计且大于零，X 取闭区间 [0, 0.5]。逐步表按时间列出入流、离散和解析出流、离散蓄量及本步余差。输出文件与输入文件分开指定。错误数据导致退出码 2。

## 保正区间及必要性

设 d = Δt，D = 2K(1−X)+d。三个系数依次为 a = (d−2KX)/D，b = (d+2KX)/D，c = (2K(1−X)−d)/D。下游采样值满足 Oₙ = aIₙ + bIₙ₋₁ + cOₙ₋₁。

**所有非负入流在零初态下都产生非负离散出流，当且仅当 2KX ≤ d ≤ 2K(1−X)。** 区间内三个系数均非负，归纳即得充分性。为检验必要性，将单位脉冲放在第 1 步，前后入流皆为零。该时刻和后续两步的出流依次为 a、b+ca、c(b+ca)。其中 b+ca = 4Kd/D² > 0。越过下界时第一项为负，越过上界时第三项为负。在两端点，零系数允许出流等于零。X=0 时下界自然满足；X=0.5 时允许步长只剩 d=K，此时输出恰好延迟一步。带外条件保证存在反例，某个平缓事件仍可能全程非负。

这个判据涉及符号。对所有 K>0 和 d>0，尾段相邻出流的比值 c 满足 |c|<1。因此带外解依然可以衰减并通过水量核算。每步以 S = 3600K[XI+(1−X)O] 恢复蓄量（m³）；用梯形入流体积减出流体积，再与端点蓄量差比较。程序同时保留负值和相应蓄量，使符号与水量可以分别审查。

## 连续方程给出的对照

定义 τ = K(1−X)。令区间左端入流为 I₀、出流为 O₀，入流斜率为 m，s 为区间内经过的小时数。由连续水量平衡与加权蓄量可得 τO′+O = I−KX m。该段的解析解为 O(s) = I₀+ms−Km + (O₀−I₀+Km)exp(−s/τ)。程序在每个折点传递解析解，并求解 O′ = 0 检查区间内的极值。峰时差按离散峰发生的时刻减去解析峰的时刻计算，初次达到峰值的时刻优先。

从静止起涨时，连续出流的初始导数为 −Xm/(1−X)。当 m>0、X>0 时，连续模型本身就会短暂出现负值。1 h 脉冲在第 1 步的连续参考为 −0.133875 m³/s。8 h 脉冲在第 3 步出现的负值则在同一时刻的连续解中消失。即便离散采样全部非负，采样点之间也可能漏掉连续解的起涨负值。

**固定三角洪峰。** 入流在 8 h 升至 40 m³/s，在 24 h 回落至零，总入流为 1,728,000 m³。各步长都命中全部折点。连续解的峰值为 32.459 m³/s，出现在 12.017 h；连续谷值为 −0.685 m³/s，出现在 0.863 h。

| 步长 (h) | 离散最低流量 (m³/s) | 离散峰值 (m³/s) | 峰时 (h) | 峰值误差 (m³/s) | 首次负值步号 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0.5 | −0.680 | 32.479 | 12 | +0.021 | 1 |
| 1 | −0.714 | 32.544 | 12 | +0.085 | 1 |
| 2 | 0 | 32.813 | 12 | +0.354 | 无 |
| 4 | 0 | 34.160 | 12 | +1.701 | 无 |
| 8 | −1.333 | 34.694 | 16 | +2.235 | 4 |

2 h 和 4 h 均在保正带内，后者的峰值误差仍比前者大。这个实验只评估给定 K、X、单河段、零基流和分段线性入流。连续参考同样采用线性蓄泄假设，不能代替下游实测流量。本节的单河段证明采用无侧向汇入假设。V3 另用 HEC‑1 刊载的观测窗研究多子河段，见下文。

## 开放证据与复算

- [试验设计](DESIGN.md)记录实施前的输入、预期和验收方式。[V0 独立有理数试算](v0.py)从隐式水量平衡直接求新出流，20 个原始观测及逐步体积余差在 [v0.csv](evidence/v0.csv)。
- [events.csv](evidence/events.csv)包含 10 场实验的峰谷、误差、体积、末态蓄量和水量余差。[samples.csv](evidence/samples.csv)包含 511 行逐时样本；`step_residual_m3` 的方向是蓄量变化减净入流。全程指标 `budget_residual_m3` 的方向为总入流减总出流减末态蓄量。
- [sign_sweep.csv](evidence/sign_sweep.csv)逐行列出 11 个 X、60 个 d/K 组成的 660 个组合及精确分数脉冲响应。h0 对应入流峰值当步，h2 对应其后两步。程序输出表中的空白首次负值表示未检测到。浮点事件以入流峰值的 10⁻¹² 为负值报告容差，有理数扫描直接判别正负。
- 事件结束后自动补零，直到离散和解析出流的绝对值都不超过入流峰值的 10⁻¹⁰。余量仍计入末态蓄量。极端参数若需超过十万个额外步长会报告未完成退水。

```sh
python -B -m unittest -v
python -B v0.py > v0-check.csv
python -B experiment.py rerun
```

用任意 CSV 阅读器比较重建表，或执行下列命令逐字节核对随附数据。图已随项目提供，重绘步骤单独需要 Matplotlib。

```sh
cmp v0-check.csv evidence/v0.csv
cmp rerun/events.csv evidence/events.csv
cmp rerun/samples.csv evidence/samples.csv
cmp rerun/sign_sweep.csv evidence/sign_sweep.csv
python -B figure.py rerun/samples.csv rerun/pulse.png
```

## 参照与比较

1. HEC-HMS 技术手册式 2、4、6 分别给出梯形水量平衡、加权蓄量和递推系数。程序按相同下标约定实现递推，再从储量回算独立的逐步水量余差。[USACE 技术手册](https://www.hec.usace.army.mil/confluence/hmsdocs/hmstrm/channel-flow/muskingum-model)
2. HEC-1 用户手册印刷第 40 页 §3.6.2 式 3.80 给出 K/(子河段数×时间步长) 的推荐区间。令子河段数为 1 后得到本文检验的两条边界。本文从脉冲系数证明该区间对离散保正的必要性与充分性，并在 X=0 时直接处理下界。[HEC-1 手册，PDF 第 55 页](https://www.hec.usace.army.mil/publications/ComputerProgramDocumentation/HEC-1_UsersManual_%28CPD-1a%29.pdf#page=55)
3. HEC-HMS 的 Mahoning Creek 实训用不同水文特征估得 2.5、3 和 4 h 的传播时间；最终演示还调节了子河段数。其峰值、峰时、体积三项比较启发了本实验的输出设计。本实验把参数和子河段数固定，采用可精确重采样的合成洪峰。[USACE 应用教程](https://www.hec.usace.army.mil/confluence/hmsdocs/hmsguides/applying-reach-routing-methods-within-hec-hms/applying-the-muskingum-routing-method)
4. Perumal 在 1992 年讨论了 Muskingum 起涨负流量的来源。本文重算已知现象，用分段线性输入的同刻解析解，把起涨时的负值和退水段的数值振荡区分开。[Perumal，Hydrological Sciences Journal](https://doi.org/10.1080/02626669209492603)

## 研制记录

V0 用有理数逐步解平衡式，验证预计的 −1/7 和 −32/343 两个反例均能通过逐步守恒。V1 增加任意均匀采样事件的命令行、分段解析峰谷、受控三角洪峰对比、卷积和独立储量 ODE 检验。此次演示使用合成输入，现场测量验证与多河段率定需要另行建立数据集。

### V2 · 十进制端点与负值报告

三份初评发现，V1 会把十进制下端点 K=3、X=0.2、d=1.2 以及上端点 K=1.5、X=0.3、d=2.1 误判为带外。V2 保留 CSV 步长和命令行参数的十进制文本，并用精确分数计算保正判据及递推系数，最后才将系数转成浮点数演算流量。以 Python float 调用时采用该数的十进制字符串；需要更多有效位时可以传入字符串。摘要同时给出可逆的参数分数字符串 k_h_fraction、x_fraction、dt_h_fraction，可直接复核超高精度输入。

`first_strict_negative_step` 给出浮点出流首次严格小于零的步号；`first_negative_step` 沿用 V1 的含义，即首次小于负报告阈值的步号。阈值的正幅度直接载于 `negative_reporting_threshold_m3_s`。例如 d=6.00000000001 h、K=4、X=.25 时，第 3 步为 −5.56×10⁻¹³ m³/s，严格负值步号为 3，超阈值步号为空。参数在理论闭区间内外的判定独立于流量的报告阈值。

[修正前 6 组记录](evidence/v1-boundary.tsv)与[修正后 10 组记录](evidence/v2-boundary.csv)包含四个十进制端点和紧靠边界两侧的样本。两侧最小测试偏移为 10⁻²⁰ h。

```sh
python -B -m unittest -v test_boundary
python -B boundary.py boundary-check.csv
cmp boundary-check.csv evidence/v2-boundary.csv
```

<a id="hec1-benchmark"></a>

### V3 · 重算 HEC‑1 的观测洪峰

HEC‑1 手册第 12.5 节表 12.5 提供 16 个观测时刻的上游入流、下游实测、局部入流和软件输出，采样间隔 12 h。V3 用该算例补充零基流合成实验。这里总 K 固定为手册最后一轮迭代表所印的 21.558 h，X=0.018。逐项抄录原表的 INFLOW、LOCAL、OUTFLOW 和 ACTUAL，时间起点换为第一条观测的 0 h，流量单位 cfs 即 ft³/s。[刊载原表，PDF 第 170 页](https://www.hec.usace.army.mil/publications/ComputerProgramDocumentation/HEC-1_UsersManual_%28CPD-1a%29.pdf#page=170) · [项目输入 CSV](examples/hec1-example5.csv)

把总 K 均分给 N 个子河段。各段初始出流等于上游初值 2200 cfs，上一段的出流再作为下一段的入流。按原表 LOCAL 列在出口加上刊载的局部来水，和 ACTUAL 列比较。程序以 1 cfs = 0.028316846592 m³/s 转成 SI 单位计算储量。在 0–180 h 的实测窗口上积分，并保留非零起、末蓄量；全河段水量余差只用各段演算的出流，等价于在出口总出流中扣回 LOCAL。该窗口的实际出流尚未退尽。

| 子河段数 | 各段处于保正带 | 模拟峰值 (cfs) | 峰值与实测之差 (cfs) | 全窗实测 RMSE (cfs) | 与 HEC‑1 表逐点最大差 (cfs) |
| ---: | :---: | ---: | ---: | ---: | ---: |
| 1 | 是 | 26,053.44 | −3,046.56 | 1,721.87 | 2,458.01 |
| 2 | 是 | 27,937.97 | −1,162.03 | 1,316.77 | 3.97 |
| 3 | 是 | 29,107.23 | +7.23 | 1,410.38 | 1,173.23 |
| 4 | 否 | 29,915.06 | +815.06 | 1,556.39 | 1,981.06 |

手册的最终选择为两段。这一配置对刊载软件输出的最大差是 3.97 cfs，其对下游实测的 RMSE 则为 1316.77 cfs。原表给出的参数和局部流量经过舍入，因此这里比较打印精度下的近似复算。观测峰值为 29,100 cfs，四种配置都在观测窗的第 72 h 达峰。三段模型的峰值更近，但两段模型的全过程 RMSE 更小。四段模型的每一段都使用了带外步长，其在这次事件中的出口流量仍全部为正。

![HEC‑1 表 12.5 的入流、两段模型和实测出流，以及一至三段相对观测的逐时误差。](evidence/hec1-event.png)

此比较使用手册率定所用的同一场观测及其已发表参数，衡量的是重算一致性和样本内拟合。新洪水、不同河段的预测精度仍需独立资料。程序没有重建 HEC‑1 的局部来水率定或优化目标。`every_stage_positive` 仅报告单级保正条件是否满足于每一段；该比较没有推导级联系统带外的完整必要条件。

```sh
python -B benchmark.py rerun
python -B -m unittest -v test_benchmark
cmp rerun/hec1-traces.csv evidence/hec1-traces.csv
cmp rerun/hec1-scores.csv evidence/hec1-scores.csv
```

要观察参数敏感性，可运行 `python -B benchmark.py alternative --k 20 --x .1 --subreaches 1 2 4`。每个时刻的储量、出口、对观测和出版软件的带符号误差都在[逐时表](evidence/hec1-traces.csv)，体积误差和窗内水量余差见[比较总表](evidence/hec1-scores.csv)。可选重绘命令为 `python -B benchmark_figure.py rerun/hec1-traces.csv rerun/hec1-event.png`。
