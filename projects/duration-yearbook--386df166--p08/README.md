# Duration Yearbook · 水文年流量历时簿

复核一个站点的逐日平均流量。报告先列每个水文年可用日期，再在相同超越概率下并列期间流量、代表典型年份的流量和各年度流量。用例是审查一项枯水统计的数据覆盖与取样分母。

## 从测站数据开始

需要 Python 3.9 或以上版本，仅使用标准库。运行示例无需联网。在本目录执行：

```sh
python3 yearbook.py examples/usgs-01491000.csv --percent 0,10,50,90,100 --threshold 0,50,100 > result.json
python3 -m unittest -v test_yearbook
```

[已生成的完整报告](examples/yearbook.json) 对应 Choptank River near Greensboro, MD。USGS 原始 CSV 共 1,465 行观测。查询覆盖 2020-09-29 至 2024-10-02，其中 WY2021–2024 共有 1,461 个完整测日。WY2020 和 WY2025 各只有 2 天落入查询窗口，台账给出空缺起止日期。这里的缺日指**输入资料**的覆盖缺口，不能据此判定测站停测。[站点](https://waterdata.usgs.gov/monitoring-location/USGS-01491000/) · [原始 CSV 快照](examples/usgs-01491000.csv)

| 超越概率 | 全期间 ft³/s | 典型年 ft³/s |
| ---: | ---: | ---: |
| 10% | 376.4 | 332.2 |
| 50% | 90.6 | 74.70 |
| 90% | 22.20 | 24.03 |

WY2021 至 WY2024 的 Q50 依次为 179、58.6、77.2 和 72.20。排序后两个中间年度的平均值为 74.70。合并四年日值重新排序后，中间测日为 90.6。两个结果分别回答“测日通常怎样”和“典型年度的日值分布怎样”。

## 输入约定

支持本例所示的 USGS OGC daily CSV，或为单一站点准备的 UTF-8 CSV：

```csv
station,unit,date,flow
station-A,m3/s,2024-02-28,0
station-A,m3/s,2024-02-29,NA
station-A,m3/s,2024-03-01,1.28
```

允许任意日期顺序。每行的站号与单位必须一致；一天只允许一行，即使两行相同也报错。日期须为 YYYY-MM-DD，日流量采用非负有限十进制数，零为有效值。空值或 NA 代表缺测。数值可用 ASCII 小数或科学计数法，系数最多 24 位，十进制存储指数为 −100 至 +100（例如 12.34 的指数为 −2）。运算采用 512 位十进制精度。输入是已按测站当地日期汇总的日均值。若站点允许逆流，显式传入 `--signed`，负日均值将保留符号参加排序。台账的 `negative_days`、`zero_days` 分别列出此类日期数。潮汐站正负号的解释以站点元数据为准。[USGS 潮汐流量方向说明](https://www.usgs.gov/centers/new-jersey-water-science-center/science/tidal-discharge-usgs-streamgages)

原生 USGS 文件须包含单一时间序列、参数 00060（日流量计量对象）和统计代码 00003（日均），仅 Approved 值可用。保留批准但带限定标识的流量；报告给出这些限定标识在全部有效输入行的计数。自备 CSV 的质量审核由数据提供者负责。

## 方法与读法

- 水文年以结束年份命名，从上年 10 月 1 日至当年 9 月 30 日。按日历逐日核验，从首行日期所属年到末行日期所属年的所有水文年都入账。缺日、NA 和未批准行分别标作 `absent`、`NA`、`unapproved`，相邻同类缺口合为闭区间。`leap_day` 表示 2 月 29 日的状态，平年为 null。
- 一个年必须有全部 365 或 366 个有效日期才能进入曲线。对于降序日值 q₁…qₙ，采用 Weibull 绘图位置 100i/(n+1)%。给定超越百分数 p，取分数秩 r=p(n+1)/100，在相邻流量间线性插值。超出首末绘图位置时取观测端点，0% 和 100% 分别返回最大值和最小值。并列流量各占一天。
- `period` 让全部合格测日各贡献一次排序；闰年有 366 个样本。`annual` 先在各年的自身秩轴上求值。`typical` 对同一 p 的年度流量取中位数，每年权重相同，偶数年采用中间两值的算术均值。
- `--percent` 接受 0 至 100 的独立百分数，以逗号分开，按概率递增输出。JSON 中流量和百分数使用十进制字符串，以保存十进制表示。行号或格式诊断发往标准错误。成功返回 0，输入错误返回 2，缺少完整年返回 3 并照常输出缺测台账。
- 可手算的三年例子见 `test_three_staircases`。各年各 365 天。第一年前 182 天为 0，其余为 100；第二年前 182 天为 1，其余为 110；第三年全年为 5。三年的 Q50 为 100、110、5；典型年 Q50 为 100。合并后第 548 个顺序值为 5。

## 核对某流量被达到的天数

`--threshold 0,50,100` 计算完整年内日均流量大于或等于给定值的天数；负阈值请写为 `--signed --threshold=-1,0,1`。每个阈值输出年度和全期间的有效日数、达到天数、其中恰好等于阈值的天数及比例。按年比例的中位数为 `typical_percent`。计算过程保留精确分数，最后将百分数按半偶舍入保留六位小数。

示例中流量达到 100 ft³/s 的日子有 689 天，其中 2 天正好等于 100，总计 1,461 个合格日。因此期间占比为 47.159480%，各年占比的中位数为 40.080470%。可在原 CSV 过滤日期 2020-10-01 至 2024-09-30，直接计数 `value >= 100` 复核。遇到并列读数时，这项计数能回答“实际有几天达到该值”。Weibull 曲线则给出指定绘图概率下的插值流量。

四年样例用于说明方法。曲线描述输入时段既有观测，无法推断洪峰重现期、季节先后或未来干旱概率。资料窗口之外的整年不作覆盖判断。

## 数据与研究依据

- [USGS 水文年定义](https://water.usgs.gov/nwc/explain_data.html) 规定跨年边界和年份标识。[USGS 马萨诸塞州低流量报告](https://pubs.usgs.gov/publication/sir20255082/full) 的流量历时计算使用完整水文年。本工具沿用完整性条件，允许用一个合格年做说明性计算。
- [Blum、Archfield 与 Vogel 2017](https://doi.org/10.5194/hess-21-3093-2017) 区分期间与典型年历时分布；本项目独立实现经验排序和逐年合并，没有拟合文中概率模型。
- [USACE Weibull 绘图位置示例](https://www.hec.usace.army.mil/confluence/sspdocs/ssptutorialsguides/r-based-statistics-tutorials/r-rstudio-crash-course-workshop) 提供降序经验超越概率依据。线性插值和端点处理是本工具的显式选择。其他发布表可能采用不同的概率位置或筛选条件。
- [USGS 原始日值请求](https://api.waterdata.usgs.gov/ogcapi/v1/collections/daily/items?f=csv&monitoring_location_id=USGS-01491000&parameter_code=00060&statistic_id=00003&datetime=2020-09-29%2F2024-10-02&limit=3000) 于 2026-12-02 获取。数据文件按响应原样保存，SHA-256 为 `32292a2aac4a33996e1f6a2a559da0b8a015413a3c5df914a688bcfaf3f4f2da`。全体记录获 Approved，且无附加 qualifier。USGS 制作的数据在美国属于公共领域，站点数据可能经机构修订。[USGS 版权与署名说明](https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits)

## 研发记录

`python3 evidence/probe.py` 可重做 V0 日历集合检查及标准库 median 对照。[V0 原始输出](evidence/v0.txt) · [迭代记录](evidence/iterations.md)
