# 两个离线工作流备选

历史初筛资料。当期四项和撤回原因请阅[最终候选研究](selected.md)。

## A · 扫描地图的控制点复核与配准

**使用者及交付**　地图档案数字化人员收到一幅带平面格网的 PNG/JPEG 和已知格网坐标。在本地点击交点，按原图像素建立至少三组非共线控制点，选择同一投影坐标系与单位。复核各点偏差、修正误点后，把同名图像、六行 world file 和记录 CRS 及各点误差的表一起交给 GIS 同事。现有实际工作见得克萨斯大学图书馆的扫描地图流程，手册提供了可下载的练习原图，也展示了怎样核对已知坐标、保存控制点、验证定位。馆方练习使用经纬度，产品若仅支持投影平面坐标，应另选有平面格网的夹具。[UT Libraries](https://guides.lib.utexas.edu/georeference-raster-data/qgis-georeference-by-map-corners)

**三个近邻**　QGIS 支持控制点、多种变换和输出文件，最直接重合。其 3.44 手册将直接写 world file 的界面选项限定在线性、Helmert 两种设置。MapAnalyst 用位移向量展示古地图失真，用户可以据此发现偏差异常的点。Allmaps Editor 接收 IIIF 栅格，记录控制点、遮罩和变换。可尝试的具体差异是从本地图像和印刷坐标直接得到通用仿射 sidecar，并附逐点剔除复核表。是否能节省足够多操作，仍需实际作业人员比较。[QGIS](https://docs.qgis.org/3.44/en/docs/user_manual/managing_data_source/georeferencer.html) · [MapAnalyst](https://mapanalyst.org/man/displacements.html) · [Allmaps](https://docs.allmaps.org/guides/georeferencing-maps)

**难点一：坐标约定。** 世界文件前四个数按 A、D、B、E 排列，最后两个数是左上像素中心。图像控件显示缩放后，采点仍须映射回原始像素。对含旋转和剪切的合成 30×30 图，已用本机 GDAL 读取六行 `2, 0.5, 0.25, -3, 500000, 4500000`，得到角点式 geotransform `[499998.875, 2, 0.25, 4500001.25, 0.5, -3]`。这是可独立复查的交换格式验收。World file 只有六个参数，CRS 单独交付。[GDAL world file](https://gdal.org/en/stable/drivers/raster/wld.html) · [GDAL 像素坐标](https://gdal.org/en/stable/tutorials/geotransforms_tut.html)

**难点二：误差含义。** 三个非共线点恰好解出六个参数，训练残差接近零时仍可能有误点。留一验证至少需要四点，每次留下的点集都须能确定变换。合成图四角 `(0,0), (100,0), (100,100), (0,100)` 和中心 `(50,50)` 应用上述变换，将中心 X 录大 10 m。本机线性最小二乘逐次去点算得四角各 6.6667 m、中心 10 m；恢复输入后应趋近零。另以三个共线点验收退化提示，以四角加一个独立测量点验收检查点误差。留一误差用来定位复查顺序，系统不据此自动删点。首版限定平面仿射且原图零重采样，纸张局部拉伸和精度认证另有工作要求。

## B · 训练赛电子打卡复核和分段成绩

**使用者及交付**　俱乐部计时志愿者拿到每人的指卡数据和分配赛道，在离线电脑上核对按序打卡的个人赛，导出有效成绩单、每人分段单及待人工复查清单。真实值班手册列出了错报组别、指卡未匹配、漏打和漏打分段单等问题。厂商 Config+ 能导出指卡全部字段，厂商说明该功能也用于处理申诉。实际厂商导出版本的完整样表仍待取得。首版若只接受自定义表，应把列映射和输入人力成本计入试用。[Orienteering ACT 值班手册](https://act.orienteering.asn.au/resources/event-management/metro-twilight-computer-operation-manager-guide/) · [SPORTident Config+](https://docs.sportident.com/user-guide/config-plus)

**三个近邻**　MeOS 能管理参赛者、人工改卡和比赛状态；Config+ 能从实体指卡取原始记录、导出和排查问题；Orienteering Organiser 的分析视图用成品成绩比较累计及单段用时。可尝试的差异是针对从读卡机导出的存档，在无硬件的第二台电脑将赛道、原始时间和匹配理由逐格对照，让总裁判复算发布前的成绩。MeOS 与本候选已有实质重合，采用意愿须通过实际俱乐部验证。[MeOS](https://www.melin.nu/meos/en/show.php?base=4213&id=4212) · [SPORTident Config+](https://docs.sportident.com/user-guide/config-plus) · [Orienteering Organiser](https://www.orienteering-organiser.net/race-analysis.htm)

**难点一：重复点与错序。** 有效路线可以夹带多打的点，重复使用同一控制点的路线要求每次分别打卡。IOF 官方蝴蝶环例子中，期望 `31,33,31,32,31`，实际 `31,32,31,33,31`，结果是 MissingPunch。一次性穷举得到最多匹配 3/5 个位置，存在 9 种同长度对齐。验收要核对状态、说明所选匹配规则并保留原始位置；若要求与官方例示的解释一致，可约定优先满足最早的路线位置，其次取最早的记录。另一条 `31,65,45,32` 对路线 `31,45,32` 应有效，并标 65 为额外打卡。[IOF 官方 XML 夹具](https://github.com/international-orienteering-federation/datastandard-v3/blob/master/examples/ResultList1.xml) · [Edmonton 俱乐部操作说明](https://www.orienteer.ab.ca/skills-and-techniques/how-to-use-sportident/)

**难点二：成绩证据和缺失时间。** 某点确已到访但时间未记，与缺卡是不同状态。IOF 示例把累计秒数、Missing、Additional 和完赛时刻分开保存。合成验收用出发 0 秒、31 在 90 秒、45 在 140 秒、32 在 260 秒、终点 300 秒，正常四段为 90、50、120、40 秒。去掉 45 后不填造 31→45 或 45→32 的分段，仍报告终点与总时长，等待有权人员裁定；错配组别修正后可重算并保留原记录。同用时有效选手按约定并列，各赛道单独排名。范围限已知固定顺序单人训练赛，接力、积分赛和硬件接入另需规格。[IOF 官方示例](https://github.com/international-orienteering-federation/datastandard-v3/blob/master/examples/ResultList1.xml) · [俱乐部复核流程](https://act.orienteering.asn.au/resources/event-management/metro-twilight-computer-operation-manager-guide/)

**取舍**　A 已有成熟离线工具，但 GDAL 可无硬件验证文件交付，完整可用性主要取决于采点交互和 CRS 记录。B 有极好的公开反例与明确志愿者岗位，数据进入工具的成本、单位读卡文件版本和赛会例外规则是更大的未知数。两者均未做用户访谈、未实现产品；本页的小样本仅用于确认技术边界。
