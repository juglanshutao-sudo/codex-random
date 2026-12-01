# 热波测深实验 · Thermal lock-in

在半无限均匀材料的同一个合成温度场里，两个探头的振幅比和相位差都可以反推热扩散率。采样稀疏、深处信号接近噪声，或者两支探头时钟错开时，这两个读数还能相信到什么程度？本实验提供已知真值、可改参数的模拟器、逐试次结果和误差审计。状态为 V1，作者已运行验证。

## 复现实验

使用 Python 3.12。核心运行和测试依赖 NumPy，画图另需 Matplotlib。复现环境为 Python 3.12.14，版本列入 requirements.txt。

```bash
python -m pip install -r requirements.txt
python study.py run --trace example.csv
python study.py run --shallow-m 0.05 --deep-m 0.20 --period-hours 12 --cycles 1.5 --samples 8 --noise 0.3 --offsets 10 23 --clock-minutes 30
python study.py benchmark --out reproduced
python audit.py reproduced
python plot_study.py reproduced
python -m unittest -v
```

在图形缓存目录受限的环境可将 XDG_CACHE_HOME 和 MPLCONFIGDIR 指向可写临时目录。run 输出 JSON，kappa_m2_s 的单位为 m²/s。null 表示无法识别，原因在 status。--samples 为每周期采样数，--cycles 支持非整数。--noise 是每支探头独立高斯读数误差的标准差，单位 K。--clock-minutes 为正时，深探头在其名义时间之后取样，但记录使用相同时间轴。--trace 写出名义秒数和两个探头含偏置的温度记录。--seed 控制相位和噪声复现。

## 模型与比较

周期 P，真值 κ，衰减长度 d=√(κP/π)，探头间距 Δz，无量纲间距 q=Δz/d。深度 z 的稳态信号为 T(z,t)=B+8 exp(−z/d) cos(2πt/P+φ−z/d)。B 为探头常数偏置。已知驱动周期，在每支探头上用最小二乘拟合常数、余弦和正弦三项，同时恢复振幅和相位。拟合无需真值 κ。模拟器用 κ 生成数据，打分程序用 κ 计算误差。

| 方法 | 从两个记录求 q 的方式 |
|---|---|
| amplitude | 取两个拟合振幅的对数比 ln(A浅/A深) |
| phase | 浅相位减深相位，折回 [0, 2π) |
| guided_phase | 从上述相位加 2πn、n≥0 的候选值中选择最接近对数振幅比的一支 |
| sample_range | 单纯对各记录取最大值减最小值，以两个极差的对数比为基线 |

各方法代入 κ̂=π(Δz)²/(P q̂²)。对数振幅比须为正。三项拟合的相对秩阈值为 10⁻¹²，重复的两个采样相位无法识别独立的正弦、余弦和常数。很小的振幅仅按浮点分辨率排除。通过该检查仍可能由噪声主导。单频相位少了整周信息，guided_phase 借用振幅给出分支先验，其误差与幅值方法相关。

## 预先声明的判据

基准为 κ=8×10⁻⁷ m²/s、P=24 h、浅探头位于表面、表面振幅 8 K、探头常数偏置 18 和 24 K。每个试次随机初相位均匀分布，主种子 71291 搭配试次编号。各方法共享同一记录，各工况复用试次编号以便配对。误差为 |κ̂/κ−1|。成功率的分母包括无解试次。误差分位数仅统计有效估计。

| 判据 | 条件 | 作者实测 |
|---|---|---|
| H1 三种谐波法各自至少 95% 落在真值 ±15% | q=1，4 周期，每周期 24 点，噪声 0.15 K | 各 256/256；极差基线 218/256 |
| H2 每个试次单周期相位误差 >100%，振幅及辅助分支误差 <10⁻⁶ | q=7.2，相同采样，无噪声 | 64/64 均满足；单周期相位给出约 61.67 倍真值 |
| H3 三种谐波法均因秩不足而弃权 | q=1，4 周期，每周期正好两个相位，无噪声 | 三种各 64/64 弃权；极差法给出的 48 个数值均超出 ±15% |

## 探索结果

![两种噪声水平下各方法成功率随归一化探头间距变化](evidence/spacing.png)

在 0.15 K 噪声和每周期 24 点下，q=7.2 时深探头的信号振幅只有 0.0060 K。加入噪声后，辅助分支的合格结果降至 11/64，振幅法降至 6/64。H2 验证了无噪声情形的分支修正，实际低信噪比造成的相位不确定性仍占主导。

q=1 时，深探头时钟晚一小时会让记录中的相位差减少 π/12。振幅法仍有 256/256 落在 ±15%，相位法降至 0/256，中位相对误差约 84%。同样的探头只记录四分之一个周期，虽有六个不同采样点，谐波振幅和相位法也分别只有 88/256 和 81/256 合格。拟合截距能消除温度读数的常数偏置，时钟偏移和短窗口有各自的影响。

[逐试次估计（gzip CSV）](evidence/trials.csv.gz) · [188 行汇总](evidence/summary.csv) · [判据核对记录](evidence/audit.txt) · [测试记录](evidence/tests.txt) · [示例输入记录](evidence/example-trace.csv) · [对应估计](evidence/example.json)

47 个工况共 3,584 次配对模拟，产生 14,336 条方法记录。原始表中 seed 与 trial 可恢复两支探头的观测数据。完整扫描含 7 个间距、3 档噪声和每周期 4 或 24 点。图中每点 64 次试验，成功率的分辨率为 1/64。结果仅刻画这些采样设计与噪声模型。场地异质性、对流、非平稳驱动、热接触、传感器频响和相关噪声都需要另行建模。

## 查阅依据及复用边界

1. Busby 在 2015 年世界地热大会论文第 2.2 节列出两个深度的振幅与时间延迟反演公式，并用于多年气象站记录。这里采用同一单位约定，以受控合成试次检验误差。该文的现场数据未随项目分发。[Determination of Thermal Properties for Horizontal Ground Collector Loops](https://nora.nerc.ac.uk/id/eprint/510780/1/jpbu%20wgc2015%20paper.pdf)
2. Beardsmore、Egan 与 Sandiford 的式 2 给出振幅对数衰减与相滞的等价关系。原文使用多频谱估计和跨频率回归处理观测数据，本实验只拟合一个已知频率，考察相位整周歧义。[A Fourier Spectral Method to Measure the Thermal Diffusivity of Soil](https://msandifo.github.io/pdfs/peer/2020_GTE.pdf)
3. Ioannidis 与 Bakas 的第 2.1 节从复温度解导出振幅与相位方法，随后将模型扩展到分层和对流。本实验采用均匀纯导热的特例，未验证分层或水分通量估计。[An Analytical Solution for the Heat Conduction–Convection Equation in Non-homogeneous Soil](https://doi.org/10.1007/s10546-022-00753-2)

实现、图表和数据均为此项目生成，未复制外部数据或源代码。NumPy 采用 BSD-3-Clause 许可证，Matplotlib 采用 Matplotlib 许可证，均作为运行依赖使用。文献版权归原作者或出版者。项目未附加单独的软件许可证。
