# 立项约定

公路施工图纸上，同一处可能有两个桩号，同一桩号也可能出现在不同实距。放样员和图纸复核员需要先还原区段，才能把道路上两处的距离交给班组。项目输出含单位、区段、方程侧别和实距的工单，设计改善指标是重复桩号的漏解数、跨方程距离的错误数，以及无效输入能否落到原始记录。没有访谈或效率计时。

2026-12-02 阅览的公开资料：

|参照与读法|所见能力|本工具追赶点和边界|
|---|---|---|
|[Missouri DOT 施工测量 §238.4.12](https://epg.modot.org/index.php/238.4_Construction_Surveying#238.4.12_Station_equation)，阅读正文|给出 185+60.3 BK 与 185+24.7 AH 共点的方程|保留两个现场标签，并以英尺复算 35.6 的桩号差。例子的起点和终点由本项目补充。|
|[Autodesk Civil 3D Station Control](https://help.autodesk.com/cloudhelp/2025/ENU/Civil3D-UserGuide/files/GUID-C3527BE0-3B6A-419A-A638-8BA618DB5B77.htm) 与 [Duplicate Station Selection](https://help.autodesk.com/cloudhelp/2021/ENU/Civil3D-UserGuide/files/GUID-09A288FE-9F1D-4024-8C26-23687848890E.htm)，阅读帮助文档，未运行产品|前后桩号、后续增减方向、重复桩号选段|保留候选及区段选择，支持多个反向段。处理沿线一维量，不含 CAD 曲线几何。|
|[Georgia DOT Basic Highway Plan Reading 第 6 章](https://www.dot.ga.gov/PartnerSmart/Training/Documents/ESD/bhpr.pdf)，阅读培训 PDF 的桩号例题|过方程时按新号段读数，跨方程计算长度|把区段选择落实到可重复运行的工单。对齐文件显式给出单位和每整桩单位数。|

完整操作是校对路线 JSON，检查各断点输入的 BK 与上段推算值，按原始距离查桩号或从桩号反查所有实距，消歧后量两处间距，最后输出工单 CSV。原始距离统一从路线起点量起。保留 6 位小数，拒绝超出表达精度的输入，不对现场读数进行隐式舍入。

负责人为 /root/p05。交付范围含 Python 标准库 CLI、示例、批量工单、证据与失败诊断。验收包括公开方程、跨段与反向、多解在同址汇合、全线缺号、端点、格式及不自洽的方程。实施者自行决定使用 JSON 字符串承载所有测量十进制、CSV 工单、支持英尺/米与每整桩 100/1000 单位。地区格式和当地采用的精度由用户指定或核对。来源仅用于理解工作流，程序和测试自写，未复制外部程序或附带原始手册。
