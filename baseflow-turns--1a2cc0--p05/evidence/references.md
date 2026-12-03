# 方法、来源与应用需求

核查于 2026-12-03。程序以公开算法说明独立编写，未嵌入参照软件的代码。

| 参照与实际查阅处 | 采用或比较的能力 | 在本实现中的验证及差距 |
| --- | --- | --- |
| [USGS Groundwater Toolbox TM 3-B10](https://pubs.usgs.gov/tm/03/b10/pdf/tm3-b10.pdf)，Base-Flow and Runoff Components | 图形工具的 BFI-Standard 支持 N、转折因子和逐日 CSV，默认 5 日、0.9。 | 命令行复现同类参数并输出每块三项比较。工具箱还提供多种分割算法和跨期汇总，本版限定一种明确的端点处理规则。 |
| [lfstat 的 baseflow 说明及 River Ray 例子](https://cran.rstudio.org/web/packages/lfstat/refman/lfstat.html#baseflow) | 比较按块取低点、转折处等于总流、转折间线性插值、首端空值的语义。 | 手算双支点例得到五日序列，年度独立探针同值。本次未运行 R 包，严格不等式、平手与尾块政策均在 README 明示，未声称二进制等价。 |
| [USGS Oklahoma Aquifers 应用报告](https://pubs.usgs.gov/publication/sir20245093/full)，Streamflow/Base Flow | 实际研究使用 BFI 区分河道基流与快流，按中心块极小值乘 0.9 对比相邻块。 | 报告提供工作流程实证。可以导出具备支撑边界的证据表供同行检查是本项目的需求推断。经验分割效果不能单凭组分守恒验证。 |
| [USGS 日值字段](https://water.code-pages.usgs.gov/dataRetrieval/reference/read_waterdata_daily.html)与 [2002 水年年报，印刷页 132](https://pubs.usgs.gov/wdr/WDR-VA-02-1/pdf/section_4.pdf#page=90) | 读取原生时间序列 ID、站点、参数、单位、状态和质量标志；对 Difficult Run 的十二个月做外部基准。 | 实际 API 时序精度高于印刷表，两者月合计存在小差异。程序保留 API 流量，验证另行给出阈值。 |

## 样本与使用

原始 CSV 取自公开 USGS Water Data API。站号 USGS-01646000，Difficult Run near Great Falls, VA，2001-10-01 至 2002-09-30，参数 00060，统计 00003。原文件 365 行及表头。估算标记保留在 2002-01-01 与 2002-01-02。随附输入为数值观测及元数据。报告的来源注明 Virginia Department of Environmental Quality 水务部门提供站点记录，样本摘取自 USGS 发布的 API；年报文字、图版和软件没有随附。

[原始 CSV 查询](https://api.waterdata.usgs.gov/ogcapi/v0/collections/daily/items?f=csv&monitoring_location_id=USGS-01646000&parameter_code=00060&statistic_id=00003&time=2001-10-01%2F2002-09-30&limit=400) · [USGS 版权与署名](https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits)

下载快照 SHA256 为 `0306211f5ca9ce8f28a2a139e4b601708672c3e2c585374d89adc2bf8a2b56f9`。API 返回顺序可能改变，复现时使用仓内冻结文件。
