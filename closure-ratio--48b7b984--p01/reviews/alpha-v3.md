# Alpha 独立最终复验 · 组成相关

review_alpha，2026-12-03 UTC。冻结版本 `9dcdb7c2781070495bcce85a195809e4c32f3dee`。在其项目根目录运行 `python -B reviews/alpha-check.py`、`python -B covariance.py`、`python -B check_proportions.py`、`python -B verify.py` 与 `python -B check_bls.py`，均退出 0。独立从 BLS 下载 2023 年报告，执行 `python -B extract_bls.py 报告.html`，输出与 data/bls-2023.csv 逐字节相同，原网页 SHA-256 为 `01c8327e0bf243355fd16cd0c0f888c7bf38ea6db630f3700ac29a54f76224ce`。[BLS 原报告](https://www.bls.gov/opub/reports/consumer-expenditures/2023/home.htm) · [独立统计对照](alpha-check.py)

**达标。** 旧实验的首个强变号 k=50、111 组达标，公开土样仍为 +0.5 与 −1。本人对组内、组间总体协方差的独立分解与正式工具一致，−0.00348952 + 0.01499664 = 0.01150711。删租后组间项为 0，准确说明了翻转机制。完全比例与极近比值的专项检查通过。真实表重做五个收入组的四项支出，份额 r 为 −0.981400；删住房和删交通后仍为负，VLR 均约 0.06911934。原评审要求的独立实测与归因均已交付。

资料选的是特定四项篮子。BLS 为组均值，因此这五个点的相关无法反推家庭内部效应。报告把实测的不翻转结果一并保留，未用选择阈值夸大家庭调查的一般性。
