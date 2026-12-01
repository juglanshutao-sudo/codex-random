# 来源与使用范围

| 已查阅的参照 | 资料性质、方法和适用范围 | 此项目的取用与差距 |
|---|---|---|
| Dunkerley, D. (2012), *Hydrological Processes* 26, 2211–2224，2011 年在线。[出版方摘要](https://doi.org/10.1002/hyp.8317) | Fowlers Gap 的裸露结皮干旱地小区滴雨器实验。14 场雨，平均 10 mm/h，含最高 25 mm/h 的早峰、晚峰和均匀雨。 | 从摘要独立录入三项产流比作为外部对照。本项目的等量矩形雨段与壤土性状是理想化设置，原论文每场包含数千次强度改变。未取得其逐场原始测量。 |
| USACE HEC-RAS 6.6 Technical Reference，*Green-Ampt*，[公式 1–3 及数值方法](https://www.hec.usace.army.mil/confluence/rasdocs/ras1dtechref/6.6/overview-of-optional-capabilities/modeling-precipitation-and-infiltration/green-ampt) | 工程水文软件手册。持水剖面以单一湿润锋近似，Heun 预测校正与隐式方法处理步长误差，另介绍多场雨时的再分配过程。 | 核查供水限制及所需参数，组件自行实现分段隐式积分和独立显式检查。未运行 HEC-RAS。本项目没有地形、汇流或事件间恢复。 |
| US EPA, *SWMM Reference Manual Vol. I – Hydrology (Revised)*，§4.4、表 4-7。[官方手册](https://nepis.epa.gov/Exe/ZyPURL.cgi?Dockey=P100NYRA.TXT) | Rawls 等对美国约 5000 份土壤测量资料的质地分型参数估计，代表值的地方差异很大。 | 名义壤土取表中 K=0.13 in/h，ψ=3.50 in。两者乘 25.4，转换成公制。Δθ=0.20、扫描轴和雨段长度由本实验设定。参数不能替代现场入渗试验。 |
| Mein & Larson (1973), *Water Resources Research* 9(2), 384–394。[出版方摘要](https://doi.org/10.1029/WR009i002p00384) | 恒定雨强下均质土壤的两阶段入渗模型。论文报告和若干土壤的实验数据及 Richards 方程解的比较。 | 采用「积水前供水受限，积水后由能力控制」的建模思想。未从论文抽取原始数组，当前独立计算也是对同一简化方程的数值复核。 |

代码、合成雨型、结果图、扫描表和说明为本项目制作。参考文献及政府网站保有各自文本、图表和软件的权利声明。所链接论文的可读摘要不等于获得全文或图表的开放再分发许可。本项目只引用来源并转录必要的数值事实，没有打包论文、图表、软件或第三方代码。
