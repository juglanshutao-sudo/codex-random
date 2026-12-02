# 参照核验 · 2026-12-02

1. Panjer, *Recursive Evaluation of a Family of Compound Distributions* (1981)。查看 Cambridge 期刊原文 PDF 的模型与离散递推，采用其 Poisson 特例建立真值，特别处理零步幅。本文给出算法族；本项目追踪一次短变换中哪些真实桶移入每个低位桶。[期刊原文](https://www.cambridge.org/core/journals/astin-bulletin-journal-of-the-iaa/article/recursive-evaluation-of-a-family-of-compound-distributions/BD6628F3853600A8F79C6A45E92938CB)
2. Embrechts & Frei, *Panjer recursion versus FFT for compound distributions*。查看作者 PDF §2 的公式 (4)–(5) 和 §3 图 1、θ≈20/M 的经验值。借用指数倾斜比较，在固定 K 下拆开同余尾部与去倾斜后的数值残差；网格只含本来就在格点上的幅值。[作者全文](https://people.math.ethz.ch/~embrecht/ftp/PanjerVsFFT.pdf)
3. Panjer & Wang, *On the Stability of Recursive Formulas* (1993)。查看原文第 248–249 页有关同号递推累积舍入和复合分布的分析。因此额外以解析值和条件卷积检查参考递推，并把前缀的判断量定义为绝对误差。其递推稳定性分析不直接给出倾斜 DFT 的末桶残差。[期刊原文](https://www.cambridge.org/core/journals/astin-bulletin-journal-of-the-iaa/article/on-the-stability-of-recursive-formulas/D37780986EDB70A0A75755D8A45D75A0)
