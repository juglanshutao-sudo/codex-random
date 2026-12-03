# P03 独立复现终验 · 评审 C

2026-12-03 UTC，Linux x86_64，Python 3.12.14。以 `git archive 06b37c86838edeea9243cc3dde83e325f557bb97:fringe-detune--4e21931763--p03 | tar xf - -C "$d"` 将该提交的项目子树解入专属临时目录，后续命令从该目录运行。作者源树未经修改。

**通过。** 原实验 405 行、增益变换实验 6 行、新增中心扫描 936 行及三张图逐字节复现。26 个选定中心、跨度 0.12 rad、谐波 0.14、无噪时复得 6 个负相位收益、20 个大步长偏差、5 个边界拟合。这些计数适用于选中的中心与模型。

主要命令为 `python v0.py`、`python experiment.py case --step 102 --harmonic .14 --span .12 --noise 0 --seed 17 --out rerun/case`、`python experiment.py sweep --out rerun/sweep`、`python gain_check.py rerun/gain.csv`、`python centers.py --out rerun/centers`、`python verify.py`、`python verify_centers.py rerun/centers`，另用 `figures.py` 的 case、atlas、centers 三个入口重绘。重开的原始扩展数据 raw_centers.npz、findings.json 和各 CSV 均通过 `cmp`。使用 NumPy 2.3.5、Matplotlib 3.10.8、OPENBLAS_NUM_THREADS=1。上轮直接网格反例仍得到 +45° 中心的负收益 −0.68667 rad。

此次将盲区公式移出 102° 扫描，在 78° 检查初相位 −117° 与 63°，在 117° 检查 −175.5° 与 4.5°。对新 CLI 生成的曝光，独立以 QR 求 241 个四帧矩阵的正交残差；四个中心在全区间最大残差均小于 4.4×10⁻¹⁶，程序报告相步不可识别、宽度 60°。分别将四个中心加 1°，零噪声同模型试验全部恢复正确相步。这个反例排除了“恒定相位必然不可识别”的推广。

上轮反例与新增独立程序的运行命令分别为 `python <评审目录>/repro/counterexample.py` 及 `python <评审目录>/repro-final/independent.py`。[独立程序](repro-final/independent.py) · [本次输出](repro-final/output.txt)
