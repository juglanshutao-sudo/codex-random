# 方法参照与样本出处

2026-12-02 网上检索后实际读取下列标准页面、PDF 章节、ADS 对象元数据和 CSV 文件。观察来自这些公开文献；产品工作流是据材料提出的设计，尚无分析员访谈或工作节时实测。

| 参照 | 实际工作与借鉴 | 本项目范围和差距 |
|---|---|---|
| CIfA, Toolkit for Finds: Pottery，Basic Record 的 Method 与 Approaches to Recording 的 Quantification / Additional information | 记录 contextual unit、胎质、片型与器形；分列片数、重量、器数，记录层内与跨层接合。圆度不规则的史前口缘可能无法可靠量读 | 逐片保留缺测和跨层出处。完整现场描述、称重和选样归原项目档案。[基本记录](https://archaeologists.net/work/toolkits/pottery/recording/basic) · [计量说明](https://www.archaeologists.net/work/toolkits/pottery/approaches-recording) |
| Oxford Archaeology, Roman Pottery Recording System §4.6，第 19 页 | 区分新断与古断及缺口与重复口，明确指出不同单元分批判读可能重复计数 | 物理接合能跨层传递并可回查明细。工作人员保留手册所需的地方分类和实物判断。[记录手册](https://eprints.oxfordarchaeology.com/448/1/OAU_Roman_pottery_recording_system.pdfA.pdf#page=19) |
| E. Biddulph, Land at Gosford, East of Kidlington (2022), Appendix B.1，表 B1.1–3 | 以单元分胎质，用片数、重量、MV 与 EVE 出报告。实报 187 片、1708 g、MV 14、EVE 1.68，R30 胎质 MV 6、EVE 0.82 | 示范不同量纲不能转换；本工具提供可复核计量，年代和 MNV 依赖另行分析。[报告附录](https://eprints.oxfordarchaeology.com/7193/1/GOLK21.pdf#page=66) |
| C. Orton, An introduction to the quantification of assemblages of pottery，JRPS 2，第 94–97 页 | 对照最小、最大个体假设及残存比例加和 | 同器证据连通后的上限按范围声明。测量误差与遗存代表性仍需分析员解释。[方法原文](https://romanpotterystudy.org.uk/wp-content/uploads/2015/03/JRPS-2-Orton-94-97.pdf) |

## 发掘档案与许可

Cotswold Archaeology (2024), *Database: detailed pottery assessment*, Archaeology Data Service，object 3077554。所属 Claverham Works, Claverham, North Somerset, April to May 2023 数字档案（2025）。版权归 Cotswold Archaeology；对象元数据标明 **CC BY 4.0**。本项目筛选、删列、增补行号、映射字段与生成示例；这些改编数据沿用 CC BY 4.0。原作者未参与本工具开发。[对象与权利](https://archaeologydataservice.ac.uk/archives/collections/view/object.cfm?object_id=3077554) · [DOI](https://doi.org/10.5284/1129192) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

- `examples/claverham/source-extract.csv` 摘取 Date=Roman 且 EVEs>0 的九条记录。source_row 为含表头、从 1 起算的原 CSV 行号。源表按 context、fabric、form 记录，一行可多片。[原始 CSV](https://archaeologydataservice.ac.uk/catalogue/adsdata/arch-6552-1/dissemination/WESTM_2023_22_Pottery_detailed.csv) · [字段字典](https://archaeologydataservice.ac.uk/catalogue/adsdata/arch-6552-1/dissemination/documentation/WESTM_2023_2_database_metadata4.csv)
- 七条 Count=1 记录进入逐片示例；结合正口沿实测识别为 rim。ADS- 编号取源表行号，仅作本地行键。Form_generic 映射至 form；保留原 context 0；EVEs 整百分数之和除以 100；原档无逐片接合边，留空。源表 MNV 列没有移入。两条 Count 分别为 3 和 4 的记录没有逐片读数，保留在摘录中，不猜测成员分摊。实际运行 `python3 evidence/check_claverham.py` 检查字段映射及筛选完整性。
- 九记录合计 14 片、580 g、92 个口沿百分点（0.92 EVE）。同一项目发掘报告附录 B 独立公布整批晚期史前/罗马陶器 48 片、1116 g、0.92 EVE。所摘正读数覆盖计量分子，片数和重量仅对应这九批，七条单片示例为 0.39。[发掘报告](https://reports.cotswoldarchaeology.co.uk/wp/content/uploads/2023/12/CR1432_1-Claverham-Works-Excavation-Report.pdf#page=43)

教学登记、接合笔记均为本项目原创虚构样本，允许以 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) 复用。上述标准、手册和发掘报告只提供事实引用与链接。Python 运行时与标准库为外部依赖，适用 [PSF License](https://docs.python.org/3/license.html)；没有打包第三方代码。

## 原表、报告与筛选分母

2026-12-03 复算采用本目录附带的 CC BY 4.0 原始 CSV，权利、作者与上列 ADS 对象一致。文件逐字节保留，SHA-256 为 `bc4b900ab57067bfb81e243717169a14c68d94151ef36845f8ecca3b07fb9e96`。也可下载原表并给 `python3 evidence/check_claverham.py original.csv` 传入副本。程序从全表提取、逐列比对摘录和七条逐片登记，输出每一步的分母与文件哈希。[可重算结果](evidence/v2/reconciliation.json)

| 范围 | 原记录行 | 陶片 | 克 | EVE |
|---|---:|---:|---:|---:|
| 档案所有日期 | 57 | 93 | 2043 | 1.15 |
| 档案 Roman + Late Prehistoric | 30 | 51 | 1153 | 0.92 |
| 发表附录 B 开头，两时期合计 | — | 48 | 1116 | 0.92 |
| 档案 Roman 且 EVEs 为正 | 9 | 14 | 580 | 0.92 |
| 上行且 Count=1，本工具登记范围 | 7 | 7 | 295 | 0.39 |

附录 B 开头分报 Roman 46 片、1107 g，晚期史前 2 片、9 g；独立累加源表对应为 49 片、1144 g 和 2 片、9 g。表 B1 胎质标签中找不到源表第 30 行 samian?（1033，1 片、3 g）和第 50 行 OXG（1073，2 片、34 g）；二者的算术和正好解释 3 片、37 g 的差额，原表两行的 EVEs 都为零。报告没有给出这两条的取舍记录，故保留两方的统计，不推定归类原因。7/7 的实测覆盖和最大器数 7 只描述筛选后的逐片台账。[附录 B](https://reports.cotswoldarchaeology.co.uk/wp/content/uploads/2023/12/CR1432_1-Claverham-Works-Excavation-Report.pdf#page=43) · [表 B1](https://reports.cotswoldarchaeology.co.uk/wp/content/uploads/2023/12/CR1432_1-Claverham-Works-Excavation-Report.pdf#page=47)
