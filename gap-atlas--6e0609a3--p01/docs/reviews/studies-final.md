# P01 独立终审 · 通过

本人 `/root/review_studies` 签核研究问题、来源、效应解释与追试。对象为 `9d62cb26ab8435147324ce91bf822187bc4dbd65` 的 Gap Atlas，已用该提交的独立导出副本实测。

1. 执行 `python -B -m unittest discover -s tests -v`，10 项通过。`python -B gap_atlas.py bench --out <临时目录>` 与 `noise-sweep --out <另一临时目录>` 均从零运行，主试和追试的 CSV、JSON 分别与归档逐字节相同。
2. 我根据原始两种 RMSE 直接计算每条增益。主试无噪声振荡曲线的 128 个 iid 增益均为正，中位数 0.734326；2.5% 噪声组 128 个均为负，中位数 −0.221730。估计单位、仅对留出观测计分和同数量掩码的解释与 V1 一致。
3. 对独立种子的追试，我把 5,760 个误差对还原为 192 条完整噪声轨迹。iid、burst 的中位增益首次下降穿越零的网格分别是 [0.003, 0.004]、[0.010, 0.0125]。用本人自选种子 1753 重抽 1,500 次，每次以整条轨迹为单位，两个掩码在全部重抽中均出现穿越。端点包络分别为 [0.003, 0.004] 与 [0.010, 0.020]。正文将此视为新种子、离散噪声网格、合成振荡信号上的探索性追试，和初始注册范围相容。

初审核对的算法与缺测文献至本版仍适用。[SciPy 的 PCHIP 算法说明](https://docs.scipy.org/doc/scipy/reference/generated/scipy.interpolate.PchipInterpolator.html) · [imputeTS 原文](https://journal.r-project.org/articles/RJ-2017-009/)
