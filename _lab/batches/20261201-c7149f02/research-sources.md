# 四个探索实验的理论依据与可证伪预测

以下为文献研究与拟议对照。文献中的定理、推导和本批实验应测的量分别说明。受控算例用来校准模型与测量，不能替代独立复现实验。

## P01 · 不规则采样与混叠

| 查阅来源和位置 | 用于判断的事实 |
| --- | --- |
| [VanderPlas, Understanding the Lomb–Scargle Periodogram，§3.2–3.3、图 9、图 24 与式 45](https://arxiv.org/pdf/1703.09824) | 等间隔采样窗的频谱呈梳状，对应精确重复的混叠。采样时间不规则会改变窗谱。周期性缺口会保留显著的窗频及其边带。 |
| [Astropy, Lomb-Scargle Periodograms，Frequency Grid Spacing 和 RR Lyrae 示例](https://docs.astropy.org/en/stable/timeseries/lombscargle.html) | 窄峰的宽度与观测总时长有关。过疏的搜索网格可能漏峰。地面望远镜实例展示了每日观测窗导致的真假候选。 |
| [SciPy, scipy.signal.lombscargle，Parameters 和 Notes](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.lombscargle.html) | 广义算法可在每个频率单独拟合正弦、余弦及常数。SciPy 的频率是弧度每时间单位，浮动均值可应对不完整相位覆盖。 |

**对照与失败预测。** 对时间点 t=jΔ，同频率族 f 和 f+m/Δ 的正弦、余弦列完全一致。即使去掉部分整格样点，这种精确混叠也应保留。将每个样点真正移出原网格，再比较同一份带噪数据在真频和混叠频的拟合残差，可检验两种频率是否可区分。建议固定时间跨度、样点数、噪声分布和搜索区间，使用同一随机种子进行配对。网格包含真频和指定混叠频，并单检偏离网格的真频。将数值并列单独标记，避免排序顺序制造“命中”。小抖动或强噪声可能使得结论消失，有限夜间窗也可留下强旁峰。报告频率定位误差、两峰分差、并列和失败次数。

## P02 · Bernoulli 百分位自助区间的覆盖率

| 查阅来源和位置 | 用于判断的事实 |
| --- | --- |
| [Wang, A note on bootstrap confidence intervals for proportions，§2、Lemma 1](https://www.sciencedirect.com/science/article/pii/S0167715213002940) | 有限样本下，样本全为零或全为一时，重抽样会退化。对单个比例，普通百分位自助区间在参数空间的覆盖率下确界为零。 |
| [Brown, Cai & DasGupta, Interval Estimation for a Binomial Proportion，§3.1.1 和 §4.1.1](https://projecteuclid.org/journals/statistical-science/volume-16/issue-2/Interval-Estimation-for-a-Binomial-Proportion/10.1214/ss/1009213286.pdf) | Wilson 区间来自反演得分检验。二项离散性会让覆盖率振荡，论文给出边界附近的低覆盖例，用于限定对 Wilson 的结论。 |
| [SAS, PROC FREQ Binomial Proportion，Wilson (Score) Confidence Limits](https://support.sas.com/documentation/cdl/en/procstat/66703/HTML/default/procstat_freq_details37.htm) | 该节给出 Wilson 公式，并区别标准与连续性校正选项，作为独立的端点对照。 |

**对照与失败预测。** 给定观察成功数 x，经验分布的 n 次有放回抽样使重抽成功数 K 服从 Binomial(n,x/n)。采用离散逆 CDF 的下分位数定义，端点是 K 的两个分位数除以 n。给定真实 p，应以 Binomial(n,p) 权重求所有 x 的加权和，指标分别为覆盖指示和区间宽度。此处“精确”描述对两层有限分布求和的方式。对 0<p<1，观察零成功的区间必漏真值，因此覆盖率至多为 1−(1−p)^n，靠近 1 同理。在 p=0 或 1 恰好覆盖；网格若只有 0、0.05、0.10……会漏掉紧邻端点的极低值。复验应含 n=1，此时自助区间在所有内部 p 的覆盖率恰为 0。Wilson 在 x=0 的上限应为 z²/(n+z²)，并检查 p 与 1−p 的对称性、浮点端点相等及预先选定的置信水平。

## P03 · 到达观察与时间平均的队列占用

| 查阅来源和位置 | 用于判断的事实 |
| --- | --- |
| [Wolff, Poisson Arrivals See Time Averages，Theorem 1、LAA 条件](https://www2.isye.gatech.edu/~spyros/courses/IE7201/Fall-13/PASTA-proof.pdf) | 对不预知未来到达的系统，以齐次 Poisson 到达观察的到达前状态，其长期到达占比与长期时间占比相同。每条有限轨迹保留抽样差异。 |
| [University of Southampton 讲义，§3.5、Theorem 3.6 和第三章习题 5](https://www.personal.soton.ac.uk/~aa1w07/v13.pdf) | 讲义给出定期到达、每次服务 9 个时间单位、到达间隔 10 的反例，可直接手算观察偏差。 |
| [Gideon Weiss, Scheduling and Control of Queueing Networks，§1.3 Example 1.2](https://assets.cambridge.org/97811084/15323/excerpt/9781108415323_excerpt.pdf) | 无限容量 M/M/1 在负载 ρ=λ/μ<1 时，系统内总人数 n 的稳态分布是 (1−ρ)ρⁿ。可与两组直方图独立核对。 |

**对照与失败预测。** 到达观察取 N(t−)，包括在服者。时间平均按各状态的停留时长加权，完整裁切热身和终点处的区间。对上述 D/D/1 完整周期，到达所见繁忙率为零，时间繁忙率为 0.9。若把到达本身计入人数，每个到达所见状态会高一。稳定 M/M/1 的时间与到达繁忙率都应围绕 ρ 波动，多个独立重复可给出重复间的不确定性。不同统计口径、遗漏无事件尾段、以事件次数代替停留时长以及热身太短都可能制造伪差异。单次 Poisson 轨迹的偏差不能推翻 PASTA；一个非 Poisson 反例只能证实等式在该设定下失效。

## P04 · 分层一维稳态热传导的面导通量

| 查阅来源和位置 | 用于判断的事实 |
| --- | --- |
| [MIT Unified Engineering，§16.4 Thermal Resistance Circuits，图 16.6、式 16.21 起](https://web.mit.edu/16.unified/www/SPRING/propulsion/notes/node118.html) | 厚 L、热导率 k、横截面积 A 的均匀层具有热阻 L/(kA)。串联层承受同一热流，各层温降可相加。 |
| [MOOSE, FVDiffusion，系数插值说明及 Example input syntax](https://mooseframework.inl.gov/moose/source/fvkernels/FVDiffusion.html) | 在正交网格上，对于正、分段跳变的扩散系数，MOOSE 解释了面法向通量连续性以及两种插值的误差差异，并给出复材网格算例。 |
| [Kadioglu, Nourgaliev & Mousseau, INL-EXT-08-13999，§4.1–4.2 和 §5.1–5.2](https://digital.library.unt.edu/ark:/67531/metadc902635/) | 两种近似对应不同的控制体假设。报告以单一非线性材料和多材料算例说明，粗网格上的瞬态热波也会出现算术平均更准确的情形。 |

**对照与失败预测。** 对理想接触、分层常系数、定温边界、无体热源且截面恒定的一维墙，面通导 G=A/(dL/kL+dR/kR)，其中 dL 和 dR 是单元中心到界面的实际距离。等宽单元给出通常的调和平均，非等宽单元需保留长度权重。单元共享同一面热流可使两种方法都满足离散守恒，因此必须另比解析热流和各中心温度。应有同质材料两法重合，高反差粗网格使算术平均高估面通导，界面对齐且按半格距离处理边界时调和模型恢复分段线性解至舍入差。交换冷热端须反转热流方向。加入未与面重合的界面时，单元材料表示可能主导误差。切勿把这些边界条件下的精度外推给瞬态、各向异性或温变导热率问题。
