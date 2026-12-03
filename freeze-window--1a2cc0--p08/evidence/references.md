# 参照、公开需求与数据出处

实际查阅于 2026-12-03。

| 参照及读过的部分 | 本项目采用的做法和已有验证 | 尚存差距 |
| --- | --- | --- |
| [NWS Aberdeen 春季冻期决策支持页](https://www.weather.gov/abr/SpringFrostFreezeDSSPage)，最后一次观测、32°F / 28°F 中位图与站点概率表 | 支持指定冻结阈值；手算验证等于阈值也算冻。NWS 将冻结与地面霜区别处理。 | NWS 给站点地图及气候概率，本工具一次分析一站、一个阈值。 |
| [NOAA NCEI 秋冻说明](https://www.ncei.noaa.gov/news/when-expect-first-fall-freeze)，首冻定义及农业用图例 | 区分站点历史观测与农田微气候，将每年首次实测冻日和种植窗口逐日相连。2002 年窗口第一次冻日在 05-17，秋季首次在 10-07。 | 温度阈值描述的是空气冷暖；页面讨论的地形、水体与城市等局地差异在本工具中未建模。 |
| [GHCN-D 数据说明](https://www.ncei.noaa.gov/products/land-based-station/global-historical-climatology-network-daily)与[定宽格式第 III 节](https://www.ncei.noaa.gov/pub/data/ghcn/daily/readme.txt) | 逐月读取 TMIN，值位为摄氏十分位，-9999 表示缺值，QFLAG 在八字符日字段的第七位。测试转录同一 Madison 时段后四项产物逐字节相同；另验带旗、缺值、闰月。 | 未导入降水、最高温等其他要素。测量和来源标志不参与冻结判断，标准 CSV 只保留质量旗。 |
| [同站 NOAA 1991–2020 常年值 CSV](https://www.ncei.noaa.gov/data/normals-annualseasonal/1991-2020/access/USW00014837.csv)，ANN-TMIN-PRBLST、PRBFST、PRBGSL 的 T32FP50 字段 | 实际读到 05/01、10/10、160 天，三项 years 字段均为 29。2000–2024 本站样本的中位数为 05/03、10/09、163 天。作为分年结果量级的独立交叉核查，两者统计时期、统计规程不同。 | 本版计算所选各年实际发生的事件，不按 NOAA 常年值方法拟合概率。 |
| [Wisconsin State Climatology Office 的 Dane County 档案](https://climatology.nelson.wisc.edu/dane-county-climate-profile/)，First & Last Freeze Dates | 1995–2024 县级 ACIS 平均春冻 04/30、秋冻 10/11，与同县 Madison 实测站的窗口相近。 | 县平均、机场站中位及期间不同，只作地域气候范围对照。 |

NWS 页面把作物选择与种植时间列为常年值应用。NCEI 面向园艺读者示范按首冻图安排作物，地区气候办公室同时公布 32°F 和 28°F 两种统计。这是已公开的需求证据。让用户指定完整试种区间、计算遭冻比例并回查某一天是本批的产品推断，没有开展种植者访谈。

## 样本许可与复现

样本为美国威斯康星州 Madison Dane Regional Airport，USW00014837，2000-01-01 至 2024-12-31 的 TMIN 数值、日期与原质量旗，来自 NOAA/NCEI 公开数据。Menne, M. J., I. Durre, B. Korzeniewski et al. (2012), *Global Historical Climatology Network – Daily, Version 3*，本次美国站点与年份节选，访问于 2026-12-03。官方元数据规定数据引用方式及使用责任，未列出该美国站观测事实的再分发许可费。仅附该站数值性节选，不转载参照网站文案、地图和标志。[数据 DOI 与使用条款](https://doi.org/10.7289/V5D21VHZ) · [GHCN 方法论文](https://doi.org/10.1175/JTECH-D-11-00103.1)

[原始定宽站文件](https://www.ncei.noaa.gov/pub/data/ghcn/daily/all/USW00014837.dly)在此次下载时的 SHA256 为 b945bc0c660d3289b9c58e53bde246365e6eead21abd3f1940ba452e1e4bab1f。随项目的标准化节选 SHA256 为 829ab47c9e5227ca8082e6a611e6460f41e7e747762d989707e501f4fe0ba024。NOAA 会更新整站文件；固定节选供离线复现。常年值 CSV 的本次快照 SHA256 为 a3a9b9a343c38efbc01bde177ca8e516bf6f4593eda4befdb28ec0e695503ec8。

```sh
python freeze.py USW00014837.dly check-raw --from-year 2000 --to-year 2024
diff -qr examples/madison-window check-raw
```

V3 在同一站实测比较 NWS 所展示的「改变冻结阈值」这一操作。0°C 等于 32°F；−2.2°C 是常用 28°F 界线的近似摄氏值，计算严格采用输入的 −2.2°C。示例两个延长期限相同的方案，历史无冻年从 6/25 增至 16/25。网站的气候概率图仍具有空间范围与外部地区对照能力；本工具针对用户自选同一站、同一年窗口以及其原始日证据。
