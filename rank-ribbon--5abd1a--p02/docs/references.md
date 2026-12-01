# 方法依据与参照

以下资料于 2026-12-01 通过网络检索并查阅。代码与实验数据由本项目自行编写、生成。

| 参照与实际查看内容 | 采用的能力 | 本项目区别与目标差距 |
| --- | --- | --- |
| Ben-Haim & Tom-Tov (2010)，论文第 2.1 节《On-line Histogram Building》（刊页 851–852），流式直方图的邻近合并与 SUM，特别是算法 1–3。[JMLR 论文](https://jmlr.org/papers/volume11/ben-haim10a/ben-haim10a.pdf) | 在固定数量的有序箱中寻找最近两点并合并权重。 | 论文使用加权平均位置和插值。这里为精确核对重复值秩而保留观测端点，查询累计权重。研究的是这一变体，未评估论文的整套树分类器或原直方图精度。 |
| Vitter (1985)，论文摘要，及 NIST Dictionary of Algorithms and Data Structures 的 reservoir sampling 定义和概率说明。[ACM 原文](https://doi.org/10.1145/3147.3165) · [NIST 算法描述](https://xlinux.nist.gov/dads/HTML/reservoirSampling.html) | 对未知流长保持固定大小的均匀无放回位置样本。用小样本全分支枚举验证均匀性。 | 采用经典逐项 Algorithm R；Vitter 论文的快速跳跃算法面向更低处理成本，本实验考察统计损失。 |
| Apache DataSketches，阅读 quantiles and ranks tutorial 的 duplicates、两种 rank 以及 retained quantiles 章节。[教程](https://datasketches.apache.org/docs/QuantilesAll/SketchingQuantilesAndRanksTutorial.html) | 对实际出现过的值用严格小于数与小于等于数定位重复值的秩区间。 | 自定义区间距离评价采用自然秩 1 至 n；没有复现 KLL、REQ 的压缩调度和概率界。 |
