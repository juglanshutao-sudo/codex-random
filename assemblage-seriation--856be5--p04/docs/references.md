# 参照与使用场景

查阅日期为 2026-12-02。以下是查阅文献后对实现所作的具体取舍。

| 已实际查阅的位置 | 对本项目的影响 | 边界 |
|---|---|---|
| Lipo et al. (2015)，引言、Fig.1、Fig.7 与密西西比河谷材料；作者区分“出现”与“频率”，以多个可行顺序表达样本分组和可能的支系。[PLOS 原文](https://doi.org/10.1371/journal.pone.0124942) | 逐条导出等分解，明确发生表的数据层级；不因选了代表解就隐去平局。 | 本项目完整排序固定的一组行；该文的频率单峰准则、分支子解与传播解释需另一套数据模型。 |
| Halekoh & Vach (2004)，巴塞尔大学保存的摘要，包含墓葬器物发生表、对器型选择的先验、顺序后验的多峰和灵敏度分析。[大学存档](https://edoc.unibas.ch/entities/publication/5cf2b371-d18e-4b13-a74c-79901a82427c) | 给外部锚点下每对组合的可辨识状况，另用受控观测误差做灵敏度研究。 | 此处完整同分解的计数无生成似然、先验或后验意义。 |
| Frerebeau (2019)，软件论文第 1–2 页，区分 incidence 与 abundance、矩阵排序、稳定性检查和 Bertin/Ford 图。[JOSS 论文](https://doi.org/10.21105/joss.01821) | 图中保留器型列标签，同时对照输入及排列结果，明示内缺口的位置。 | 二值数据没有器物频率，故不用条宽来暗示数量；不会生成绝对年代估计。 |
| folio 的 Compiègne 使用说明及其数据表。资料来自 Lacroix (1997)，五个约一世纪的时段和 16 种陶器，说明明确期号自老至新。[数据字典](https://packages.tesselle.org/folio/reference/compiegne.html) · [原始发表](https://doi.org/10.3406/pica.1997.1945) · [数值镜像](https://raw.githubusercontent.com/vincentarelbundock/Rdatasets/master/csv/folio/compiegne.csv) | 打乱五行、匿名、将正数转换成 1，随附可人工检算的现场资料实例。 | 这是既有分期的汇总，二值化会丢失主要频率差异；不能用于校正真实现场的漏报率。 |
