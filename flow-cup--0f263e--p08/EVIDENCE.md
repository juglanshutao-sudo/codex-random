# 立项和证据

**对象与目标**　让公路土工实验室技术员在交班时从 CSV 原始双试验记录查回每个含水率和 25 击读数，明确可以继续报告的量与必须复测的罐。输入包括样本号、类别、罐号、击数、空罐／湿总重／干总重及观察。输出为样本台账、逐项 JSON 和可独立打开的 SVG。登记时对照了 sieve-passport（20261201-a93e6c-P07，筛分粒径）与 hydrometer-book（20261201-7e91ac-P08，糖度和发酵比重）。本项目处理两种土工试验的称量配对、对数击数回归和非塑性观察。

**难点与门槛**　湿总质量与湿土净质量易混，干土接近零时会放大误差。同侧测点可形成数学直线，却不能插值确定 25 击读数。PL 缺一份、超过复测门槛与实测无法成条分别要求不同的处理。冻结目标包括已知直线交点误差小于 1e-8 个百分点、坏质量阻断对应结果、非塑性与单纯缺测可区分、每个复核码能回到输入行。打印图读值与原质量计算可能不一致，V0 保留两种拟合和原书值，V1 采用原质量。

## 工作流证据

资料核查日期为 2026-12-02 UTC。以下为发布单位或软件作者提供的资料。教材为公开培训样本，没有提供工程验收报告或实验室访谈。

| 实际查阅的作品及范围 | 直接观察 | 与本项目能力比较及余差 |
|---|---|---|
| [FHWA 1624，整张液塑限记录表](https://highways.dot.gov/sites/fhwa.dot.gov/files/docs/federal-lands/materials/forms/13026/1624_02-07.pdf) | 液限和塑限分栏，要求罐号、两次总重量、空罐、击数，另设 NP 和曲线位置 | CSV 保留这些测量字段，支持多样本并能从汇总回查。正式表还能记录工程批号、取样人和签字流程 |
| [FHWA Participant Workbook，印刷页 31–45、121–123](https://www.fhwa.dot.gov/pavement/materials/hmec/pubs/module_b/lab_manual.pdf) | 多点法三个击数段、总跨度、半对数图；第 122 页给出可录入的称量及图示结果；第 44 页给出无法测定以及 PL ≥ LL 时的 PI 约定 | 输入取自原始表。程序提供确定性的回归及读图差额；教材还覆盖操作手法、单点法与设备校验 |
| [FHWA Geotechnical Aspects of Pavements，第 5 章表 5-21 及图 5-9](https://www.fhwa.dot.gov/engineering/geotech/pubs/05037/05a.cfm) | 工程指南把液塑限与土体稠度区间关联，说明闭槽和搓条需实验员观察，并指出判断的主观性 | 允许携带实测 NP 原因。软件无法从质量数据重建试样制备及现场观察 |
| [GEOSYSTEM LabSuite 实现的计算说明，§1.1–1.4](https://geosystemsoftware.com/products/labsuite4/downloads/limits4calculations.pdf)及[录入帮助，LL、PL 与 NP](https://www.geosystemsoftware.com/products/labsuite5/webmanual/tlmtestentry.html) | 真实软件从罐重与击数计算多点回归、平均 PL；先按选择精度取整再算 PI。允许在没有塑限数据时选择 NP | 本程序公开所有原始行与计算式，整数台账和复测策略明确。对照软件还提供罐重数据库、不同土样状态、单点法及含水率相关指标 |

由公开工作表与软件流程推断，带出处的批量复核有现实用处。来源未给出采用意愿、节省工时或错误率，因此没有量化这些效果。输入只转录联邦机构公开教材的数值事实；V1 未收录原图。V3 随附用公开联邦工作表填写的教学副本，见阶段记录。交班数据、代码、SVG 与测试为本项目原创。CSV 计算使用 Python 标准库。V3 可填写 PDF 的可选输入使用 pypdf，离线运行。

## 版本

- V0 于 2026-12-02 独立重算三点，保存可执行探针和输出。
- V1 于 2026-12-03 完成运行、导出和 12 个单元／集成测试。复验使用 examples/fhwa.csv 及 examples/shift.csv，两次导出保存在 evidence/fhwa 与 evidence/shift。源码签名见 evidence/v1.sha256。独立评审结论由评审人填写。

- V2、V3 于 2026-12-03 完成。[版本证据和使用范围](evidence/v3/stages.md)
