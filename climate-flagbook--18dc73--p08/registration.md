# 立项与参照

P08 日值旗标簿在批次 20261202-18dc73 登记，登记序号 921。分析员拿到站点原始 .dly 文件，需要从月汇总回到改变结果的日期、原始整数和三个旗标。[共同登记提交](https://github.com/juglanshutao-sudo/codex-random/commit/f316340088ed233ea8e8b3cafa95b3ad364cae1e)

## 可核实的需求

2026-12-01 查看美国陆军工程兵团水文工程中心的公开实操课。教程先剔除带质量旗标的日降水，再带研究者回到原始数据，按站和日期找到带标的大值，向原始报告求证。传统做法要在 R 的两组数据、旗标说明与历史报告之间核对。本文从该流程推断，将排除日期、站号、QFLAG 和源行放入可复算导出有助于逐笔核查。实际改善指标为能否从月值直接定位造成差异的一日。本次以真实站档演示定位，未测量分析员操作时长。[USACE 水文质控练习，第 3–11 步](https://www.hec.usace.army.mil/confluence/sspdocs/ssptutorialsguides/r-based-statistics-tutorials/regional-precipitation-frequency-analysis-using-r/bonus-task-quality-control-investigation)

2026-12-01 查看 GHCN Monthly Precipitation v4 方法论文。作者生成月降水量时把 GHCNd 可疑日值视作缺测，另行限制月内缺报和跨月累计，并检查漏报被错误记为零的月份。这提供了日值质量决策会影响月总量的生产流程依据。本工具的完整月阈值取全日覆盖，另示观测日小计。[GMP4 论文 GHCNd 方法段](https://www.nature.com/articles/s41597-024-03457-z)

## 三项参照和实际差距

| 参照与查阅范围 | 借鉴并核对的能力 | 本版差距 |
| --- | --- | --- |
| [rOpenSci rnoaa 的 ghcnd / ghcnd_read 函数文档](https://docs.ropensci.org/rnoaa/reference/ghcnd.html)，查阅用法、输出与缓存说明 | 月记录含站点、三个旗标和日槽，来源应可追溯。CLI 留存原始字段、文件摘要和行号。 | rnoaa 还有联网检索、站点发现、缓存及多站合并。本版使用已下载单站文件。 |
| [R VFS 的 read.dly 函数文档](https://search.r-project.org/CRAN/refmans/VFS/html/read.dly.html)，查阅输出字段和州立学院站示例 | 将缺测码映为无值并换算温度降水单位，同时保留旗标。样本站和月均温以相同输入域验证。 | VFS 还能为水文模拟提供参数并支持雪要素。本版聚焦三项日值的质控对照。 |
| [GMP4 数据产品方法论文](https://www.nature.com/articles/s41597-024-03457-z)，阅读日到月的方法和适用限制 | 聚合前判定哪些日值可用，月统计附有完整性判据。 | 官方产品允许有限缺日并处理多日累计与邻站空间一致性。本版的完整字段要求全部日期可用，部分统计字段保留可核查小计。 |

以上对照基于文档和论文阅读。独立运行的是本项目 CLI；未对 R 软件包及全球产品开展整体验证。

## 验收与区别

采用公历闰二月、真实质量旗标和缺测降水日，外加构造的带标大值与损坏记录进行检验。判断标准是排除日能定位至源行、转换单位正确、两个策略分母正确、缺报月无完整月值、输入中断后没有半套导出。相近历史作品 cf-lens 处理缩放前的存储域有效性，本项目以 NOAA 月行日槽、三类旗标和公历长度为计算依据。
