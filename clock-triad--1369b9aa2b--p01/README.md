# 三钟归因台

如果实验室只有三台振荡器，测得 A−B、B−C、C−A，能把抖动分回每一台吗？这个离线实验用已知绝对真值的模拟数据，检验三角帽估计的收益与失效条件。频率残差用同一归一化单位，方差用该单位的平方，平方损失用四次方。

## 运行

需要 Python 3.9 或更高，仅用标准库。在本目录运行：

```sh
python -B run.py examples/bench.json
python -B run.py examples/bench.json --json --raw trials.csv > result.json
python -B sensitivity.py examples/reference.json
python -B sensitivity.py examples/reference.json --json --raw reference-trials.csv > reference-summary.json
python -B v0/check.py
python -B -m unittest -v
```

第一条命令并列打印目标钟 A 的配对比较；完整 JSON 包含三个钟的结果及相同观测的两世界证书。CSV 的一行是一种情景、一个记录长度、一次模拟中的一个钟。修改配置的 sigma（3 个独立噪声标准差）、scenarios（命名的 3 个共模载荷）、seed、lengths 和 repeats 可重复不同实验。重复运行同一配置和 Python 版本得到相同记录。

## 读结果

长度 96 时，在默认 160 次配对模拟中，独立噪声条件下，三角帽相对于把 A−B 全部方差归给 A 的基线，将均方误差降低 8.80（95% 模拟区间 8.22 至 9.37）。当 A、C 同受载荷 3 的扰动，帽估计低估 A 的噪声，均方误差增加 67.05（63.71 至 70.39）。两项预登记预测均获支持。在载荷 [1.5,3,0] 条件下，A 的真实方差 3.25、期望帽估计 −1.25，160 次中 159 次出现负估计。完全同模时即使全是正估计，差分仍看不见共有噪声。[预登记](PREREG.md) · [运行输出](evidence/demo.txt) · [逐次原始估计](evidence/trials.csv) · [完整报告](evidence/report.json)

## 若改用另一台参考钟

对同一批记录改用 A−C 作直接估计，默认 n=96 时，独立钟下的解析损失差由 −8.593 变为 −0.389，共享 A/C 扰动下由 +69.383 变为 +11.287。参考 B 是预登记中的基线。替换参考 C 后，两项比较的方向延续，差值明显缩小。

追加试验固定 A、C 噪声并改变 B 的独立噪声标准差。以 B 作参考时，独立情景的解析损失差在 0.26452 处由正转负，共扰情景在 2.93341 处由正转负。独立情景在 B 标准差 0.25 的模拟区间 [−0.0056, 0.0053] 包含 0，160 次重复无法分辨微小的优势。以 C 作参考时，B 仍参与帽估计：独立情景在 5.03955 处失去优势，共扰情景在默认网格的相邻点间均未见符号变化。这些结果适用于指定噪声模型；识别真实钟的共同噪声仍需要外部信息。[追加方案](SENSITIVITY.md) · [32 项比较](evidence/reference-demo.txt) · [2,560 次配对记录](evidence/reference-trials.csv)

## 方法与可证伪条件

取各钟为独立分量 σᵢεᵢ 加同一因子 λᵢz；四种驱动在每一时刻各自独立、服从标准正态，时刻之间独立。每条记录使用 n−1 分母。若 Vᵢⱼ 为成对差分的样本方差，目标 A 的帽估计是 (V_AB + V_CA − V_BC)/2，另两个钟循环置换。对照钟依次为 B、C、A。

实现先计算独立噪声差与共同载荷之差，避免将微弱读数加到很大的相同干扰后丢失精度。实测帽直接由同步对比量在线累计带符号协方差。这个逆解亦等于 A−B 与 A−C 的样本协方差。记两者的总体方差为 p、q，协方差为 h。帽估计的高斯方差为 (pq+h²)/(n−1)，而 A−B 基线的方差为 2p²/(n−1)。两者分别加上相对真实方差的偏差平方，给出解析 MSE。配对损失差的标准误取逐试次差值的样本标准差除以重复次数的平方根。结果中的区间估计的是模拟均值；工程置信区间还需要仪器噪声、漂移及同步误差模型。独立、小样本和相关三种原因可以产生不同的负值比例；一次负值无法唯一诊断原因。

精确证书将长度 8 的同一序列逐项加到三个钟上。与原钟正交的附加分量使绝对样本方差从 8/7 变为 40/7，三条差分的每一项均相同。完整输入值和两套绝对读数见 [V0 证书](evidence/v0.json)。

## 强共模反例

运行 `python -B run.py examples/common-carrier.json`，或用 `python -B sensitivity.py examples/common-reference.json` 改换参考。此处三钟的共同载荷均为 10⁶，独立噪声的标准差均为 10⁻⁵。默认参考 B 下，两种估计的绝对均方误差都接近 10²⁴，分别舍入再相减会报 0。解析损失差约 200；400 次记录的配对均值为 198.00479，模拟标准误为 2.40328，95% 区间 [193.29436, 202.71521]。两种参考在此配置的两个网格点均为正。[评审反例回放](evidence/v4-loss-replay.txt) · [逐次记录](evidence/common-trials.csv) · [双参考结果](evidence/common-reference-demo.txt)

V4 逐试次用 (帽−基线)×(帽+基线−2×真值) 计算配对差。CSV 的 truth_residual 保存真值舍入的低位，paired_loss_delta 保存该试次比较结果。理论计算将输入所代表的数值转为精确有理数，单独输出解析 loss_delta，交叉点按精确符号二分。JSON 中单独报告的 hat_mse 与 base_mse 可因浮点舍入而相同；复核差值请读取 analytic.loss_delta。模拟读数与输出仍使用双精度浮点数。

## 参照与来源

- Riley 的《Handbook of Frequency Stability Analysis》印本第 93–95 页给出同时配对、参考噪声修正与负估计的限制。这里采用固定采样间隔的白频率噪声与普通样本方差，没有推广到色噪声或多 τ Allan 稳定度曲线。[NIST SP 1065](https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication1065.pdf)
- Tavella 与 Premoli 讨论相关频标、负估计及协方差矩阵非唯一性。本实验用显式共同驱动控制协方差，真值仅用于评分；从差分推断任意完整协方差矩阵超出可识别范围。[NASA NTRS 原文](https://ntrs.nasa.gov/citations/19920024130)
- AllanTools 的 three_cornered_hat_phase 文档列出三对观测、独立假设和按钟反演公式。这里保留带符号的方差，读数来自模拟，未对接其实测相位文件。[AllanTools 函数说明](https://allantools.readthedocs.io/en/latest/functions.html#allantools.three_cornered_hat_phase)

本项目的代码、文档、配置与算例均为原创，实验记录由上述命令生成。本目录未授予这些原创内容开源许可，权利由相应权利人依法保留。上述文献和软件文档仅以链接引用，各来源的原有权利及使用条款继续适用。迭代与回归记录见 [实验记录](ITERATIONS.md)。
