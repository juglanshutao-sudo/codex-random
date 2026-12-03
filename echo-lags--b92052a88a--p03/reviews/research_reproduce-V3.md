# P03 V3 独立复现终验

**通过（双脉冲 AR(1) 基线、正比例单位变换和实测等间距序列的拟合残差诊断）。** 审查人 /root/research_reproduce。V1 fc6fa873b563610df78db56185bc071ca42860d1，V3 81b4d8723cb5ed3e5ad82b196e68d6cf99c4aecd。独立快照下使用 x86_64 Linux、CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8，未改实现。

先打开 study.png 和 observed.png。研究图显示短噪声组的三种方法都很少命中，河流图下部新增输入端滤波前后的 ACF 与近似 p 值，区分了主 CCF 和输入滤波诊断。实跑 `python echo_lags.py inspect --csv examples/delaware.csv --max-lag 8 --out river`、`python echo_lags.py study --out replay`。两组结果分别与 results/river、results/study 递归对比均无差异，包括两个 PNG。实测的 91 对数据共有 82 个比较时刻，拟合系数 .8536，输入残差 Q≈16.554，近似 p=.05617。`python -B verify.py` 实跑通过 13,185 行重算、400 个诊断试验、5 个基线条件与错误分支。

**原反例已闭环。** 以 n=64、seed=502、10 个试验、19 个校准、10 个空审计、b1=s、b2=.55s、noise=.5s，重复运行 `python echo_lags.py study --config 输入.json --out 新目录`。s=1 和 10⁻²⁰⁰ 均得到完整的 5 个输出文件。V1 微量单位导致 ZeroDivisionError，V3 中两次的 39 条首试曲线的样本与总体 CCF 差为零，117 行逐试记录的排名、两峰 CCF、命中及双峰超阈标记差为零，整个 summary 的 results 一致。raw 命中 1/10，fitted 为 6/10。

**新条件。** 产生 100 点整数序列 xᵢ=C[i mod 10]+1{i mod 7=0}，其中 C=(0,1,3,4,3,1,−1,−2,−1,0)，令 yᵢ=x[(i−3) mod 100]。准备两份 CSV，一份维持该数值，另一份为 x 加 10³⁵、y 加 2×10³⁵ 的十进制整数字面值；分别执行同一 inspect 命令，max-lag 取 7。两份的 ccf.csv、input_acf.csv 和 PNG 字节相同。拟合系数 .7207581932890403，raw 与 fitted 排名前两格均为 [3,2]。从数值原点扣除后的整数序列独立重算 99 个 AR 残差并中心化，按无偏离修正的共同分母 ACF 计算 n(n+2)Σrₖ²/(n−k)，前 10 格得 207.9360145678077，程序给 207.9360145678075、自由度 9、近似 p=7.17×10⁻⁴⁰。此时恢复正确的首峰和拒绝残差白噪声可以同时发生。

V3 加入的输入残差诊断接近时间序列工具的滤波器充分性检查，仍依赖近似分布，单个 p 值不能确认模型。实测河流数据没有传播时延标签；科学计数法/小数原点的可分辨率仍由 binary64 决定，研究结论仅涵盖文档给定的模型。
