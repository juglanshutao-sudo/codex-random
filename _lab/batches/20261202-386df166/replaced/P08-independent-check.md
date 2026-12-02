# 386df166 P08 跨批查重独立结论

审查人 /root/discovery，查验本地 lab-registry 分支 claim-386df166 的 32cd6d5 及其父提交、lab-source/_lab/catalog/README.md 和当前所有登记摘要。

| 登记 | sequence | UTC 日期与时间 | 添加登记的提交 |
|---|---:|---|---|
| 20261202-4e21931763-P05「一条断面的流量」 | 1180 | 2026-12-02 18:36:51 | e720bcf |
| 20261202-386df166-P08「Current Panels · 河流垂线归算」 | 1231 | 2026-12-02 18:38:20 | 32cd6d5 |

两题使用同一断面的测距、水深、速度观测，按中断面法划分每根垂线的代表宽度，求各小区通量再累加。对不同测速规则、负速度及逐区质量提示的支持属于同一核心方法的实现细节。前批优先。本批应保留旧登记痕迹并按协调流程换题。

## 优先替补：水文年流量历时簿

用户是复核流量统计的流域分析人员。输入一个站点的日期、日均流量与统一单位，输出按水文年列出的完整性台账、跨合格年份的期间历时曲线、各完整水文年的历时曲线和按同一超越概率取逐年中位的典型年曲线。读者可区分“全部测量日”和“典型年份”两种取样单位，追溯某一年因哪几日缺测被剔除。先前两项登记处理单次空间横断面，替补处理多水文年的时间分布，用户任务、数据、算法和输出均已改变。

- USGS 已把完整水文年作为流量历时统计的纳入条件，并发布实际测站对照图。[马萨诸塞州低流量报告](https://pubs.usgs.gov/publication/sir20255082/full)
- USGS 研究区分全时期曲线与典型年曲线。[每日流量概率分布研究](https://www.usgs.gov/publications/probability-distribution-daily-streamflow-united-states)
- 水文年从 10 月 1 日至次年 9 月 30 日。USGS 数据获取示例含 USGS-01491000 在 2023-10-01 至 2024-09-30 的整水文年；可拉取多个年份，按参数 00060、统计 00003 筛选日均流量。[日期定义](https://waterdata.usgs.gov/statistics-documentation/) [实测数据读取示例](https://water.code-pages.usgs.gov/dataRetrieval/articles/read_waterdata_functions.html) [参数与 CSV 获取](https://water.code-pages.usgs.gov/dataRetrieval/reference/read_waterdata_daily.html)
- 给定阈值的经验超越占比可按计数直接作为独立 oracle。若还导出给定超越概率的流量，应明示降序秩和插值约定，可采用 Weibull rank/(N+1)，在概率网格内线性插值，边界显式记录。USGS 不同研究也采用其他 plotting position；README 应标明本工具所用约定。[USACE 课程中的 Weibull 示例](https://www.hec.usace.army.mil/confluence/sspdocs/ssptutorialsguides/r-based-statistics-tutorials/r-rstudio-crash-course-workshop)
- 验收反例：9 月 30 日与 10 月 1 日分属不同水文年，水文年 2024 有 366 日，2 月 29 日缺失会把该年排除；合法零流量计入测日，NA 不计；重复日期不能填补缺日；全为常数的年份有平坦曲线；三个水文年分别含不同流量阶梯，能区分合并全部日值和逐年插值后取中位。区分无整年可用、单位混杂、重复日期等输入失败。

查过 flow.duration / water.year / hydrologic year / streamflow / exceedance / 水文年 / 流量历时 / 流量持续 / 枯水 / 逐日流量 / 超越概率。现有结果邻近水压换算和两项单时点断面通量，并未发现按完整水文年计算期间及典型年流量分布的登记。

放大机曝光试条已有 stopstrip-ledger--2791--p05（挡位与覆盖剂量），且 20261201-68f0cdf3/P07 已有感光阶梯测定。另起暗房试条的差异需额外实证，优先级低于流量历时替补。

候选尚未登记。此审查仅基于上表指明的协调快照，最终新声明前仍应刷新并复核同一主题。
