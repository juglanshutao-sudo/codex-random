# 来源与工作流核对

本项目在 2026 年 12 月查阅了三份开放报告/指南。例表仅摘录数量事实与定位符，未复制原报告或插图。

|参照与位置|核对到的工作方法|本项目的对应能力与差距|
|---|---|---|
|Colchester Archaeological Trust，Report 1499，第 7 节，表 4、表 6、附录 4|表 4 分列 pottery、CBM，陶器总计 16 片、42 g、0.11 EVE。附录细到地层/陶质/器形记录，一袋可含两种陶质，表 6 按地层合计。|六行数值逐一抄录为观测，另给标注教学的聚合重放。保留原 finds no.，单独生成内部批次号；数量表支持沿地层或陶质回看实物记录。原报告还包括年代、直径、装饰等列，这个交接表仅覆盖计量部分。|
|Chartered Institute for Archaeologists，Toolkit for Finds Reporting: Pottery，Approaches to pottery recording / Quantification|基本记录同时保留上下文、片数、重量。rim EVE 使用口沿图量得的残存圆周百分比，与其他器数估算方法分开。|工具接收专家完成的测量；不从照片求直径，不推断同一器物或 MNV。将 25% 与 0.25% 区分并拒收无单位数值，各项计量独立导出。|
|Internet Archaeology 40，Elms Farm，The Late Iron Age and Roman Pottery，Key Pottery Groups 与 The pattern of pottery supply|KPG 1 表中 GROG 为 124 片、1536 g、1.14 EVE，%Weight 与 %EVE 两列分别汇总。供应分布图用实心方块表示某种陶质在场但 EVE 无法测得。|提供按陶质的重量与已测 EVE 并列列示，带状态数和明细。器物组可累计超过一个 EVE。本项目固定以整份输入作为对照总体，若希望复算某个 KPG 的组内份额，要导入该组的独立登记表。没有图件空间分析功能。|

在 West Mersea 附录 4 的彩色格线中，F22/F48D 的 2 落在 EVE 栏，问号落在右邻的直径栏。同表 F02/F48D 的两格为 5 和 220，F25/CH 的两格为 4 和 160，可用作对齐检查。F22/DJ 的问号落在 Comments 栏。F07 的 18/19 g 歧异保存在样本说明中。附录的空格没有表达专家已亲见“无沿”或“口沿不可测”，编码时单独保留为 unrecorded。借用 Elms Farm 的在场标志不等于判定那些 West Mersea 空格的成因。

- [CAT Report 1499，表 4 所在页](https://catuk.org/wp-content/uploads/2025/05/CAT-report-1499.pdf#page=14)
- [CIfA Toolkit for Finds Reporting: Pottery，v1.0](https://www.archaeologists.net/sites/default/files/2024-11/CIfA-Toolkit-for-Finds-Pottery_v1.0.pdf)
- [Elms Farm，The Late Iron Age and Roman Pottery](https://intarch.ac.uk/journal/issue40/1/3-2.html)

## V3 对照深化

附录 4 给出录入值，表 6 独立按地层给出片数和克重。以表 6 的 F02、F07、F22、F25 四行作为第二条核对路径，防止某些转录错误在全场相加时相互抵消。[表 6 对账值](examples/table6_targets.csv)

Elms Farm 的供应图强调陶质仅知在场时仍应可见。coverage.csv 因此把“已见口沿却无法量”和“原表未给口沿状况”分开计量。F22 有两批，各占组重 50%，其中一批给出了 EVE。任何输出都无法从剩余 1 g 推断失去的圆周百分数。[地层状态明细](demo/by-context/coverage.csv)
