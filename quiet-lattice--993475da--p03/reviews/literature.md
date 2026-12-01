# P03 文献与假设评审

批次 20261201-993475da。独立评审任务 `/root/research_sources`，2026-12-01。审阅版本 `864d26c6623eff7aba84551ccb30f66187b8d600`，主文件 SHA-256 为 `e8367eb912ccffea1fbb71e4befb4bcac1d3d4a317ecf96b03232c6b7df265e7`。结论为通过，适用范围为声明的理想 8 位量化器、输入和有限记录。

## 核对原文

核对 AES 1992 年综述的出版社摘要与 Wannamaker 等作者稿。后者说明同步减法均匀抖动下的误差分布，定理 5、6 给出双均匀叠加时总误差前两阶矩及 Δ²/4 方差。恒定的前两阶矩允许条件分布随输入变化。用有限量化轨及过载反例划清使用条件，与该研究的定义一致。[AES 综述](https://aes.org/publications/elibrary/elibrary-page/?id=7047) · [作者稿第 36 页](https://www.robertwannamaker.com/writings/ieee.pdf#page=36) · [正式论文](https://doi.org/10.1109/78.823976)

Analog Devices 将相干采样定义为观察窗内含整数个周期。用 503 个周期、16,384 个样本和矩形窗符合这个定义；项目将结果限定于特定频箱功率与合成信号。[Analog Devices 应用说明](https://www.analog.com/en/resources/technical-articles/coherent-sampling-vs-window-sampling.html)

## 实际复核

`sha256sum quiet_lattice.py` 与上述值一致。`python evidence/probe.py` 在 x=0、0.5 两处分别得到 TPDF 的 P(|e|<0.25) 为 0.74182、0。对未过载的三种量化流程逐一比照编码和解码，减法分支确实减去同一份随机数。

另以 CSV 的 h2_power 至 h9_power 八列逐行相加，再跨 12 次试验求算术平均，最后对功率比取 10log₁₀。TPDF 为 18.1002735 dB，减法抖动为 23.1506850 dB，联合 20 dB 判据失败。按各偏移重新取最大值，TPDF 和减法抖动的均值偏差为 0.0013835、0.0018638，方差偏差为 0.0010198、0.0003044；减法抖动的最大经验分布距离为 0.0030943。均符合协议中的 H2 界限。[固定判据](../protocol.txt) · [逐次正弦](../evidence/tone-trials.csv) · [逐偏移测量](../evidence/dc-pooled.csv)

## 出版意见

无结论阻断问题。可补充的一项低严重度解释是有限窗噪声底的量级。理想独立零均值误差下，八个单侧正频箱的期望功率为 16σ²/N。代入两种理论方差后，噪声底为 0.000244141 与 0.0000813802 LSB²，相对于普通量化的归档功率，对应 17.9456 与 22.7168 dB，已经落在 20 dB 的两侧。建议把这组基准与失败的 H1 并列，以解释窗长改变会怎样影响数值。当前 README 已提醒读者频箱包含宽带噪声。协议、源码和归档结果在同一 Git 快照中首次出现，具体冻结时间来自作者记录。
