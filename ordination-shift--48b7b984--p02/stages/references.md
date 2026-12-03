# 参照实读记录

2026-12-02 UTC 阅读下列三个官方函数手册的算法、返回值或实例章节。

| 参照及版本 | 实际查到的处理 | 本实验的采用与差距 |
|---|---|---|
| [ape::pcoa，5.8](https://search.r-project.org/CRAN/refmans/ape/html/pcoa.html) | Details 说明只在非对角平方距离增加两倍最负特征值的模，并给出正轴坐标。Value 同时保留原始及修正谱。实例从相异度作图并投影解释变量。 | 保存两套完整谱，明确 c 与 2c 的约定，增加逐样本邻居核对。尚未做约束变量、双标图或其他几何修正。 |
| [stats::cmdscale，4.6.2](https://search.r-project.org/R/refmans/stats/html/cmdscale.html) | Details 与 example 说明构形只确定到平移、旋转、反射，图轴需等比例。add=TRUE 使用 Cailliez；GOF 以谱绝对质量或正惯量为分母。 | 以保留正轴为比较组，输出原尺度距离应力、负惯量占比。测试以点积和距离核验。未实现 Cailliez 或作为 R 包分发。 |
| [ecodive::pcoa，2.4.0](https://cmmr.github.io/ecodive/reference/pcoa.html) | Method 和 Negative eigenvalue corrections 解释 Lingoes 在中心化空间平移谱、保留向量。该实现用矩阵向量乘和 Lanczos 求部分谱，且按相对容差跳过数值负根。 | 数值零用相对谱容差，保留全维误差与 k 切开重根的标记。当前使用稠密完整分解，未达该工具大规模部分谱的内存与运行表现。 |

以上比较来自文档实读；本版本用解析四环、点积重建及完整实验核验，未执行跨 R 包数值交叉验证。
