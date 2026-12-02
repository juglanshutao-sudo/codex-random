# 数据与方法来源

实际查阅日期为 2026-12-02。

1. Oliver A. Kern, Andreas Koutsodendris, Jörg Pross（2021），《Palynological data for the Late Glacial and Holocene (14.5–0 ka BP) from Füramoos, Southern Germany》，Data in Brief 39，107650，附表 mmc1.xlsx。全文的分析方法给出 Lund 批次 1031，每片 20848 ± 691，体积约 1 cm³；其分母排除 Cyperaceae、严格水生分类群及蕨类孢子等非花粉成分。实读两张表的样本 ID、深度、原计数、标记和已发表百分比，发现可有半粒计数，保留十进制精度。论文仅展示主要分类群，不能将其简单加总当作论文陆生和。[论文 DOI](https://doi.org/10.1016/j.dib.2021.107650) · [全文及授权](https://pmc.ncbi.nlm.nih.gov/articles/PMC8640243/) · [出版方原始附件](https://ars.els-cdn.com/content/image/1-s2.0-S2352340921009252-mmc1.xlsx)
2. D. A. Willard 与 C. W. Korejwo，USGS Open-File Report 00-306，Chapter 7，Methodology。实际岩芯以实测花粉与标记的比值乘加入量，再除实测干重，报告每克干沉积物浓度。采用此计数比值的结构，同时明确本工具需要 cm³ 体积，质量值不能作为体积输入。该报告的 12542 ± 416 片批数据不混入 Füramoos 或训练数据。[USGS 第七章](https://pubs.usgs.gov/of/2000/of00-306/chapter7/)
3. Louis J. Maher，CAP Newsletter 20(2)，1997。《Statistics for Lycopodium Tablets》示例批次 710961 给出 5 片组合均值、组标准差，并讨论如何转换到一片或多片。实读 1–10 片表后，将输入字段限定为每片均值，并把加入的整片数绑定到制样；本版本报告点估计，未利用该方法推算置信区间。[CAP 原文与表](https://canadapaly.ca/library-resources/lou-mahers-tips/)
4. Kern, Oliver A.; Koutsodendris, Andreas; Süfke, Finn; Gutjahr, Marcus; Mächtle, Bertil; Pross, Jörg（2021），Late Glacial and Holocene palynological data from Füramoos, Southwestern Germany。PANGAEA 页面列明 13 种参数，深度用 m，AP 与各类群用 %，许可 CC BY 4.0。此库可供外部复核已发表百分比；本项目的原计数与百分比都来自第一项论文的 Excel 附件，字段与深度 cm 遵循原附件。[PANGAEA 数据 DOI](https://doi.org/10.1594/PANGAEA.929748)

## 许可及再现

第一项论文及附表按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 提供；版权归原作者。这里原样再分发的 `kern-2021-mmc1.xlsx` 的 SHA-256 为 `57f8beb37e55058a167f808c42a41ea662871f6434351ede2ad109ac41217056`。如需重新获取，请使用上方出版方链接并核对摘要。本项目的 MIT 软件许可不替代源数据署名义务。

`examples/furamoos` 与 `evidence/public/public-crosscheck.csv` 是基于该表的转换与派生计算，同按 CC BY 4.0 提供。处理保留两张表同样本 ID 与深度，忽略无样本 ID 的尾部单元格，排除会与组成类群重叠的汇总列。原始表 P 列拼写 “Plantagiaeceae”，展示名采用论文的 Plantaginaceae。历史整份观察用单个聚合范围表示；`raw-row-*` 是来源表行号，FU-2017 为项目用的合成岩芯标签。没有补造逐片视野、精确体积或地层年龄。代码未改动源表行序、标签或观测值。[标准库提取与核验脚本](../tools/furamoos.py)
