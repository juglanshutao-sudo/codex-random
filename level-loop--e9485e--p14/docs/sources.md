# 方法参照与数据来源

查阅日期为 2026-12-01。读数和限差的来源与用途分别如下。

| 参照 | 已有方法与可核对细节 | 本项目采用的部分与范围 |
|---|---|---|
| [NOAA Manual NOS NGS 3, Geodetic Leveling，§3.7、§3.8](https://www.ngs.noaa.gov/PUBS_LIB/GeodeticLeveling_Manual_NOS_NGS_3.pdf#page=134) | 章内页 3-66 以 1.60 km 的双程测段展示 3√1.60 ≈ 3.79 mm，说明超限后的复测与剔除。§3.8 将原始观测记录作为后续分析和平差依据。 | 成果同时保留原始测站、来源行及控制点，高程与读数可核对。手册例子使用往返平均测段长度，此工具的 L 是用户任务单定义的单路线总长。因两类检查的里程口径和用途有别，程序要求显式给系数。美国联邦机构发布，仅援引章节及方法，未收录原书图表。 |
| [ICSM，Guideline for Control Surveys by Differential Levelling，SP1 v2.2，图1、表5与表6](https://www.landgate.wa.gov.au/siteassets/documents/location-data-and-services/surveying/guideline-for-control-surveys-by-differential-levelling_v2.2.pdf#page=12) | 表5检查往返互差，表6用已归算的高差沿 2.85 km 附合线分配 −7 mm 闭合差。BM3、BM4、BM2 的公布调整高程为 17.868、16.623、21.750 m。指南区分单路线和更复杂的最小二乘测网。 | 样本 icsm-table6 为数值改编。用作者构造的等效后前视对编码原表三个已经归算的高差，列中“等效段”不能解释为真实仪器设站。标准入口通过本项目 CLI 与原表逐点对照。来源 © Commonwealth of Australia (Geoscience Australia) 2020，ICSM Geodesy Working Group，按 CC BY 4.0 使用。[许可](https://creativecommons.org/licenses/by/4.0/) |
| [NGS LOCUS，Description of Output Files](https://www.ngs.noaa.gov/locus/outputfiles.xhtml) | .ph1 报表包括起算高程、沿线距离与观测成果；.adj 标注约束和调整报告，以残差及归一化指标标出待检段。[服务说明](https://ngs.noaa.gov/locus/LOCUS.xhtml) | 本工具给使用普通 CSV 手簿的技术员，在同一行并列原始与改后量，提供简单单路线分配。LOCUS 还处理重力及观测系统改正和测网约束。仅查阅美国政府服务的公开说明，未上传观测，未调用其处理引擎或复制其软件。 |

院区、支渠及超限转录均为作者编写的练习数据，文件中的基点和任务单为虚构示例。四份文本成果由本项目程序生成。运行时只依赖 Python 标准库。

V3 的中间基点复核还参考 NOAA 手册中对沿线已知点进行比较的做法。原书说明控制点之间出现高程差跳变可提示异常；本项目针对有独立已知高程的简单路线，报告相邻控制点的分段实测差、限差与原始行号。各段与全线同时通过是本项目的任务规则。教学用 TP-2 高程卡和正反读数为本项目新编。[NOAA Geodetic Leveling，控制点比对](https://www.ngs.noaa.gov/pub/corbin/precise%20leveling%20materials/precise-leveling-workshop/Manuals/Geodetic_Leveling_NOS_NGS_3.pdf#page=180)
