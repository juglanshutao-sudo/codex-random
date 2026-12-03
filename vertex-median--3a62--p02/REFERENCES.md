# 参考作品和实际差距

检索与查阅日期为 2026-12-02。三项来源承担不同角色，代码、案例与数据均由本项目独立编写生成。

| 来源 | 实际查阅范围 | 已有能力与本项目选择 |
|---|---|---|
| Vardi & Zhang, *The multivariate L1-median and associated data depth*, PNAS, 2000-02-15 | PubMed 核对书目信息，PMC 直达页遇验证码；从可读的论文全文镜像核对第二节公式 2.3–2.9。 | 论文指出经典迭代可能在样点停止，给出同址质量、方向合力及修正映射。这里复现原式，并让两条路径输出相同单位的凸支持面证书与失败样本。 |
| Pillutla, Kakade & Harchaoui, *Robust Aggregation for Federated Learning*, 2019 预印本、2022 期刊版 | 作者论文 PDF 的补充材料 A.1–A.3，核对式 11、15 和算法 4。 | 论文提出截断分母以平滑距离，并分析半径带来的误差。我们采用同一截断形式、扫描三个相对半径，同时保留两种目标和第 0 步成绩。未实现其联邦学习、隐私聚合或训练实验。 |
| PostGIS, *ST_GeometricMedian* 官方手册，2.3.0 起提供，2.5.0 加入 M 权重 | 实读参数、容差、未收敛行为及 MultiPoint 示例；没有运行 PostGIS。 | SQL 接口文档说明按相邻迭代的距离变化停止并返回几何对象。教学 CLI 换成同起点对照、逐步残差及区间，不能替代其空间数据库和 3D 能力。 |

文献反映的是作者报告的奇异点问题和公开接口的具体停止准则。让学习者亲手观察同一个起点的两种判据，是本项目据此做出的教学设计，未进行用户访谈。

- [Vardi & Zhang 书目信息](https://pubmed.ncbi.nlm.nih.gov/10677477/) · [论文全文镜像](https://studylib.net/doc/7983148/the-multivariate-l1-median-and-associated-data-depth)
- [Pillutla 等论文摘要与版本](https://arxiv.org/abs/1912.13445) · [2019 年 v1 原文，补充材料 A.2 式 15](https://arxiv.org/pdf/1912.13445v1) · [作者论文 PDF](https://projects.iq.harvard.edu/files/kakade/files/1912-13445-2019.pdf#page=19)
- [PostGIS 官方函数文档](https://postgis.net/docs/ST_GeometricMedian.html)

来源按各自出版方或项目许可提供。本文仅链接、引用书目信息和描述算法；未复制论文、文档例程、图像或第三方数据，也未引入其源代码。

2026-12-03 根据独立文献评审，另行打开并核对 arXiv v1 全文的 38 页版式、附录 A.2 式 15 和算法 4，补入固定版本链接。
