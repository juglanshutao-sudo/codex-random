# 方法来源

2026-12-01 查阅以下原始文档与源码。

| 来源 | 核对位置 | 与本项目的关系 |
| --- | --- | --- |
| [Room EQ Wizard · RT60 Graph](https://www.roomeqwizard.com/help/help/html/graph_rt60.html) | RT60 Calculation、RT60 and related parameters、相关系数说明 | 确认平方响应反向积分，以及 EDT、T20、T30 的三个区间。REW 讨论了前段陡降和小房间低频扩散性不足。本项目保留每段的时间范围与残差，解释范围限为单通道宽带。 |
| [python-acoustics · t60_impulse 源码](https://python-acoustics.github.io/python-acoustics/_modules/acoustics/room.html#t60_impulse) | bandpass、倒序 cumsum、linregress 与外推因子 | 对照积分方向和斜率的时间单位。该实现先分频、再取最接近目标 dB 的采样。本项目在宽带曲线上要求有效覆盖端点，用完整区间内的采样拟合，另外拒绝噪声和短尾。 |
| [MathWorks · rt60](https://www.mathworks.com/help/audio/ref/rt60.html) | Measure RT-60 from Room Impulse Response、输出 rtsummary 定义 | 检查同一实测记录不同频带或区间有互异的 EDT/T20/T30，以及噪底余量不足时的缺失输出。这里采用自己的双尾窗估计与积分能量余量，未复现 MATLAB 的分频器及各项 ISO 指标。 |

程序由本项目独立编写。以上参考用于理解定义和参照工作流。与另一个数值实现的逐项比较见 [真实录音复现](field-reference.md)。
