# 依据与公开样本

## 手册中的现场记录

Turnipseed 与 Sauer 的 USGS Techniques and Methods 3–A8（2010）在印刷页 2–3 的式 (2)–(6) 给出内点和边界半区法，图 2 展示技术员的机械流速仪、声学仪器及数字野外记录。图 2A 的记录同时列位置、部分宽度、深度、点测速层、速度、面积、部分流量，可以从总量追溯观测。项目覆盖其中已换算成法向速度的单次机械测速表，仪器转数/计时标定与测次评级另行完成。图 1 最右端为有水深的边界，需估定速度，在程序范围之外。[USGS 原始报告，第 19–20 个 PDF 页面](https://pubs.usgs.gov/tm/tm3-a8/tm3a8.pdf#page=19)；[官方书目及目录](https://pubs.usgs.gov/publication/tm3A8)

`examples/red_creek_sheet.csv` 是图 2A（印刷页 4、PDF 第 20 页）数值列的手工转录。表面注明 Red Creek near Leesburg, VA，Oct. 31, 2010，测次 587，从 REW 到 LEW；作为已出版示范表使用，独立观测档案未核验。转录保留尺读数 1–71 ft、各点水深、速度法、单点已校正速度或双点原读数，以及纸表面积和流量。单点选择校正栏，尤须留意 65、68 ft 行的方向系数；双点段原表未标斜交修正。岸端未测速度，留空。取原图数字，不依赖搜索引擎的表格 OCR。[原图 2A](https://pubs.usgs.gov/tm/tm3-a8/tm3a8.pdf#page=20)；[本次实际阅读的同报告 PDF 镜像](https://mwcc.siglerh2o.org/media/library/content/discharge-msrmnts-at-gaging-stations.pdf#page=20)

`examples/convert_sheet.py` 用 1 ft = 0.3048 m 精确转换长度和速度，生成 SI 表。原表逐行面积相加为 143.6 ft²、部分流量相加为 73.39 ft³/s。程序全精度积分分别为 143.645 ft²、73.5356 ft³/s，面积高约 0.031%，流量高约 0.198%。纸表先取整宽深面积、均速或部分流量后再加总，两种工作流存在可测量的取舍。例 34 ft 行纸表用 6.4 ft² 和 0.74 ft/s，原读数计算为 6.42 ft² 和 0.745 ft/s。软件输出该行原值，便于明确定位差距。

## 与另外两项参照对照

|参照|读到的工作条件|本项目实现与边界|
|---|---|---|
|US Bureau of Reclamation, Water Measurement Manual, 第 10 章 §15|内点边界取前后半距，测点可以不等距；文末给出选点时的床面线性误差与速度变化指导。|程序导出每个中点和部分流量，能以原观察行号回查。断面形状和相邻点间真实速度分布未知，不能单凭这张表验证现场采样充分性。[Midsection Method](https://www.usbr.gov/tsc/techreferences/mands/wmm/chap10_15.html)|
|同手册 §12|距水面 0.2 和 0.8 倍水深的速度平均；浅水常用 0.6 法。文中也描述剖面、积分、表下等其他方法，且有水深适用条件。|输入校验确保单点或双点字段互斥，不据水深自动切换已记录的方法。设备适用水深、特种方法等应按仪器和现场条件另行判断。[Methods of Determining Mean Velocities](https://www.usbr.gov/tsc/techreferences/mands/wmm/chap10_12.html)|

已有海洋瓶采清册检查离散样本质量旗。本项目的计算单位是带宽度和面积的断面小区，以有符号流量求和，保留垂线到总量的对应关系。
