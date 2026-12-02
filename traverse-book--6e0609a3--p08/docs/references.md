# 现场工作流与数据出处

2026-12-01 UTC 查阅下列三个公开原始来源。本项目实际运行了自己的 CLI 和测试，Trimble Access 与 ArcMap 的能力描述来自相应产品手册。

|参照|直接可查的工作|本项目的实现范围与差距|
|---|---|---|
|Trimble Access，Traverse calculations|由测站依序求导线闭合，可分步调整角度、距离并保存站点；Compass 按相邻测站间距离分配误差。|输入来自定向完成的平面记录，保留每边权重及改正数。仪器采集、设站、角度及高程平差需另行完成。[Trimble 手册](https://help.fieldsystems.trimble.com/trimble-access/latest/en/cogo-traverse.htm)|
|Esri ArcMap 10.1，About adjusting a traverse|用已知终点求观测闭合差，提供多种调整方法，Compass 会改变各边方向与长度。|区分附合及闭合环，导出前后坐标；当前方法限于直线边的 Bowditch，无 GIS 图层或 Transit、Crandall 模型。[Esri 手册](https://resources.arcgis.com/en/help/main/10.1/01m7/01m70000003v000000.htm)|
|UNSW，Bruce R. Harvey 编《Survey Computations》，2023-07-20|第 4 章讲解按原边长分配改正并核算坐标。Example 3 有实测附合导线、角度调整、控制坐标与坐标平差表。|以已调整方位角为入口，逐站在毫米位对照已发表结果。原教材还讨论测站间辐射点、控制方向核查等前后工序。[教材第 4 章 Example 3](https://www.unsw.edu.au/content/dam/pdfs/engineering/civil-environmental/sage/teaching-and-learning/textbook-and-theses/BRH_Survey_Comps_Textbook.pdf#page=145)|

这些资料支持外业导线闭合核查和教学复算场景。没有进行使用者访谈或推断独立 CLI 的市场规模。

## Willis Street 三边数据怎样重制

实测由 Sian Elliott、Matthew Cooper、Simon Chow 和 Keirnan Smithson 于 2007 年在 UNSW 附近完成。数据出处为 Bruce R. Harvey 和 UNSW School of Civil & Environmental Engineering 的教材，版权属原作者与机构。这里只录入少量观测、控制点和坐标事实；没有分发教材、图表或电子表格。完整教材的使用条件见其 PDF 第 2 页。以下处理和示例阈值由本项目负责。[教材原件及使用条件](https://www.unsw.edu.au/content/dam/pdfs/engineering/civil-environmental/sage/teaching-and-learning/textbook-and-theses/BRH_Survey_Comps_Textbook.pdf#page=2)

1. 从 PDF 第 146 页（印刷页 4-19）的 MGA 距离中选出沿 D210B、ST A、ST B、D811 的三条主导线。对 BG361 的支线属于辐射点，单列在教材中。
2. 从 PDF 第 147 页（4-20）提取这三边已改正的度分秒方位角，以及起点坐标和末站已知坐标。保持距离在 MGA 格网上的原单位米。
3. 将数字置入四列 CSV，将控制点抄入 JSON。示例最低精度 1∶5000 由本项目选作教学阈值。教材按不同小数位打印中间量，故比例对照取教材的约数 1∶9400；测站坐标按教材的 0.001 m 分辨率比对。
4. [环形对照](../examples/loop.csv) 为本项目自造的整数边长用例，便于逐项用分数手算。
