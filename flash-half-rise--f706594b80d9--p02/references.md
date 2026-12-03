# 研究参照 · 查阅于 2026-12-02

| 来源及实际查阅范围 | 与本实验的对应和差距 |
|---|---|
| Parker 等（1961），论文摘要（CiNii 索引）记载了前表面短闪光、绝热样片以及后表面温度历史的测量装置。[论文](https://doi.org/10.1063/1.1728417) | 用后表面归一化曲线的半升温时间作基线，只研究热扩散率。本实验未测量材料、热容或导热率。 |
| Cape 与 Lehman（1963），SciX 索引的论文摘要区分加热持续时间、圆柱形样片和辐射损失的影响，并区分脉冲时间与热响应时间的相对大小。[论文](https://doi.org/10.1063/1.1729711) | 按脉宽相对于半升温时间分组。隔离时间效应，平板绝热，不含有限半径和辐射。 |
| Carr（2019），出版商索引正文摘要与引言，列出均匀厚度、恒定物性、均匀吸收等 Parker 假设，并提出利用后表面曲线积分的估计量。[论文](https://www.sciencedirect.com/science/article/pii/S0009250919300685) | 以完整时间曲线作为对照信息源。本项目比较的是方脉冲卷积最小二乘，未实现该论文的积分估计量。 |
| NETZSCH，实际阅读仪器网站的 “Improvements on Pulse Correction” 一节，厂商列出等效方波、重心、双指数校正，并展示长脉冲低估趋势的仿真。[应用说明](https://analyzing-testing.netzsch.com/en/products/thermal-diffusivity-and-conductivity/lfa-707-stratoflash-classic/advances-in-pulse-correction-routines/) | 直接对应方波与重心方法。仪器软件能结合实测脉冲与热损失模型，本项目只比较公开实现、理想方波和人为时钟误差。 |

这些参照用于确定物理问题及比较对象；未访问商业软件或引入第三方测量数据。
