# 叠窗自由度 · 立项与预注册

研究价值：观察“95%”频点区间在共享样本时能否按标称频率覆盖真实 PSD。目标是复现既有理论并明确有效边界。比较窗、重叠与数据模型时保持相同记录。最终输出 CSV、可重新使用的图与可复现实验命令。

预注册（2026-12-02，首次仿真前）：实数零均值单位方差高斯白噪声，记录 1024、分段 128、fs=128 Hz、周期 Hann/矩形、无去均值、算术平均、完整分段。固定 4,096 条独立记录，PCG64 种子 24681。主判据为 Hann 窗、75% 重叠、19 Hz。对比独立分段 2K 和有限段数加权窗重叠修正 ν。以点状真实 PSD 为目标；若修正实测覆盖不在 93–97% 或较独立假设提高不足 3 个百分点，主预测失败。0% 重叠时两法相同。87.5%、50%，另一种窗，DC/1 Hz/Nyquist 检验外推。DC/Nyquist 只有一个实分量，另做“误用内部自由度”诊断。三个独立种子分组可由 CLI 替换。所有实测比例保留分子、分母和 95% Wilson 采样不确定性。

范围反例：平稳 AR(1) φ=.98、单位方差初始分布，窄峰位于 DC。对同一组 Welch 区间比较对真实点谱和窗平滑后的期望的覆盖；加窗平均偏差不能靠修改自由度去除。用解析自协方差 φ^|lag| 求谱窗平滑期望，避免把样本均值当真值。固定输入长度，换窗后的目标有意分开展示。各频点均为逐点区间。

实读的三个参照：
- P. D. Welch (1967), pp. 70–72，乘窗能量归一化、段间周期图协方差、端点方差加倍和局部平谱前提。追赶其可解析比较，以覆盖率检验有限数据的卡方近似。https://blog.ioces.com/matt/posts/colouring-noise/welch-1967.pdf
- P. E. Johnson、D. G. Long (1999), The Probability Density of Spectral Estimates Based on Modified Periodogram Averages，第 I–II 节，重叠高斯记录的谱估计可写作二次型，有限样本分布未必是单一卡方；用精确矩与仿真分别检验均值和方差。https://www.scp.byu.edu/long/papers/TSP1999MayJohnson.pdf
- SciPy signal.welch，参数、Notes、density 示例，显式传窗、detrend=False、mean、按 fs 和窗能量归一化；以 SciPy 作独立数值对拍。https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.welch.html

查历史总索引 Welch、自由度、重叠分段未命中；旧选题“带内秤”因与并发 QuietRail 重合移除，仅保存其前期资料。
