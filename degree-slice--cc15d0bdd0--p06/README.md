# 积温切片 · Degree Slice

农事气象资料整理者可以用一张逐日账表回答两个问题：从日高低温估出来的热量有多少，有小时测温可对照的日子里又偏了多少。示例使用美国内布拉斯加州 Lincoln 8 ENE 气象站的真实春季记录。2024 年 5 月 2 日，10–20 °C 水平截断下，单正弦给出 3.640 °C·d，小时积分为 2.553 °C·d。同一组阈值，次日估计与小时积分之差变为 −0.937 °C·d。

负责人为 P06 独立作者。批次 20261202-cc15d0bdd0，C 类，Python 3.10+ 标准库。当前提交包含 V0 与 V1，供独立复验。

## 运行与交件

在本目录执行，示例与测试均可离线运行。

```sh
python3 -B probe.py
python3 -B degree_slice.py --daily examples/daily.csv --hourly examples/hourly.csv --lower 10 --upper 20 --unit C --csv days.csv --json summary.json
python3 -B test_degree_slice.py
```

第二条命令会打印每日三项度日、两个带符号的偏差、小时覆盖、各方法有效日数和总计，并生成便于交表的 CSV、JSON。输出日期按台站日历排列。观察本次的真实缺测及前后日，可缩短区间：

```sh
python3 -B degree_slice.py --daily examples/daily.csv --hourly examples/hourly.csv --start 2024-05-05 --end 2024-05-07 --lower 10 --upper 20 --unit C
```

| 目录或文件 | 用途 |
| --- | --- |
| `degree_slice.py` | 命令行入口、温度曲线与积分、配对结算 |
| `examples/daily.csv`、`examples/hourly.csv` | NOAA 站点日极值、小时末气温样本 |
| `prepare_sample.py` | 下载官方原表并再生两份 CSV |
| `probe.py`、`test_degree_slice.py` | 可独立运行的 V0 风险实验和 V1 数值、流程检验 |
| `evidence/` | V0/V1 原始输出、逐日明细、单输入实跑、校验输出、原表与样本 SHA-256 |

## 资料格式与累计口径

- 日表列为 `date,tmin,tmax`，日期为 YYYY-MM-DD。小时表列为 `time,temp`，时间以 YYYY-MM-DDTHH:00 记录整点测温。两张表分别表示同一座站、同一固定标准时区。将夏令时民用时刻换算到固定标准时；跨午夜的测点由相邻两天共享。
- `--unit C|F` 同时指定输入温度与上下阈值的单位。默认用相同单位输出度日。可用 `--output-unit F` 或 `C` 换算所有度日和差值。温差换算采用比例 9/5 或 5/9。CSV 的 `tmin_input,tmax_input` 始终保留输入单位。
- 可只给日表。日极值缺一个就留空两个估计。只给小时表且 25 个点齐备时，另以这些采样点的极值估计日模型，并在 `extrema_source` 标记 `hourly_extrema`。若提交日表，其中缺失的极值保持缺失。空值、NA 均代表缺测，其他数据源的哨兵值应先按来源规则转为空值。重复行、倒置极值、非有限值、非整点或带偏移时戳会报错。
- `--start` 与 `--end` 为含首尾的站点日期，可覆盖全缺的日期。未给范围时由数据推定，小时表最后一个午夜仅作为前一日右端点。每个小时区间都要求两端有效。每天 24 段均齐备才能给出小时度日。`covered_hours` 为可算区间数；`missing_points` 的 24 表示次日零时。
- CSV 中的每日空格表示该路径数据不足，0 表示完成观测但没有过阈热量。`*_subtotal` 是截至该行的有效日小计，缺日之后仍可读取此前小计；整段无有效日则为空。JSON 的 `subtotals` 配各自的 `valid_days` 阅读。`paired_sums` 和 `paired_bias` 限于三法共同有效日，其中 bias 是**累计差**，单位为度日。完整的区间累计要求该方法有效天数等于日历天数。
- CLI 面向一个站点的温度资料审核，阈值由使用者按既定研究或生产模型给定。样例阈值用于演示跨阈日，对特定作物发育期的解释还需要该模型的起算日与热量标定。

## 如何算

水平截断的有效温度为 `max(0, min(T, U) − L)`，日积分的单位为 °C·d 或 °F·d。日模型拟合从当日最低到最高再回到最低的对称周期。对每个阈值 k 计算 `E[max(T−k,0)]`，以上、下阈两结果之差给出截取面积（下阈面积减上阈面积）。曲线完全位于阈值同一侧或温度恒定时，直接使用整段面积。

当阈值落在日极值之间，单三角过阈面积为 `(Tmax−k)² / [2(Tmax−Tmin)]`。对单正弦，取中点 m、半振幅 a、角 θ = arccos((k−m)/a)，过阈面积为 `[(m−k)θ + a sin θ]/π`。小时对照单独处理实际时序：在相邻整点之间连直线，在每个过阈时刻分段，再对各段求梯形面积并除以 24。例如 8→24 °C 一小时内先后跨过 10 和 20 °C，有效量为 5.625 °C·h，直接平均两个截断端点仅得到 5 °C·h。

## 实测资料及复取

Palecki, M.A., J.H. Lawrimore, R.D. Leeper, J.E. Bell, S. Embler, N. Casey (2013)，U.S. Climate Reference Network Products，NOAA National Centers for Environmental Information。取 NE Lincoln 8 ENE（WBAN 94995，40.85°N，96.57°W）2024-05-01 至 2024-05-14 当地标准时，并取 5 月 15 日 00 时作右端点。访问日期 2026-12-02。[数据集 DOI](https://doi.org/10.7289/V5H13007) · [网络说明，Diamond et al. 2013](https://doi.org/10.1175/BAMS-D-12-00170)

每日高低温来自 daily01 的 T_DAILY_MAX、T_DAILY_MIN。小时记录使用 hourly02 的 LST_DATE、LST_TIME 及 T_CALC；后者取整点结束前最后五分钟的平均，是整点温度的近似。全小时平均 T_HR_AVG 具有不同时间含义。官方哨兵 −9999.0 进入样本时转换为空格。5 月 6 日 22 时正好有这一缺值。[日值字段](https://www.ncei.noaa.gov/pub/data/uscrn/products/daily01/README.txt) · [小时字段](https://www.ncei.noaa.gov/pub/data/uscrn/products/hourly02/README.txt)

以下命令在新目录重取官方年表并输出样本散列。逐个比较终端中的 SHA-256 与 `evidence/source-hashes.txt`；NOAA 可能随质量回查更新年表。随附的是联邦机构 NOAA/NCEI 发布的观测数值子集，美国境内属公有领域。公式与代码独立编写，外部大学页面仅作方法参照。来源标注与样本一同保留。[NOAA 数据政策](https://www.ncei.noaa.gov/sites/g/files/anmtlf171/files/2023-12/NCEI%20PD-10-2-02%20-%20Open%20Data%20Policy%20Signed.pdf)

```sh
python3 -B prepare_sample.py --out fresh-sample
```

## 需求证据和参照

2026-12-02 查阅下列一手材料。公开观察是生产者需要按台站和起算日维护积温、有些关系使用小时测温、不同模型规定自己的估计方法。由此推断，当档案同时有日极值和小时资料时，共同有效日数和逐日偏差有助于复核来源变化。该需求推断来自公开流程，尚无现场用户访谈。

| 实际查阅的参照 | 起点、V1 已达到的行为及仍有的差距 |
| --- | --- |
| [UC IPM 的积温概念与方法](https://ipm.ucanr.edu/WEATHER/ddconcepts.html) | V0 只能用合成日说明形状假设。V1 可按相同的单三角、单正弦及水平上截断做跨阈结算；UC 还覆盖双曲线与其他上限模型。 |
| [OSU IPM 的计算方法规范](https://hopper.science.oregonstate.edu/CalcMethods.html) | V0 用 1440 个切片近似。V1 对称日周期改用过阈面积解析式，与 8,192 点独立求积交叉验证；OSU 还列出作物专用速率函数与模型配置。 |
| [OSU MyPestPage 的台站与逐日工作流](https://instar.biossys.oregonstate.edu/mypestpage/) | V0 只能查看控制台上两条构造曲线。V1 从实际台站 CSV 生成带日期的估计、小时对照、累计和缺测审计；MyPestPage 另有多站选择、事件日期和模型图表。 |

可观察的改善是同一阶段的累计比较有明确分母：本站 14 个日极值均有效，小时仅有 13 个完整日。三角法与小时法各自小计是 71.557 和 69.062；取共同 13 天，三角法是 65.883、小时是 69.062，累计差为 **−3.180 °C·d**。直接相减两个覆盖不同的总数会给出相反的方向。

## 阶段记录及验收

| 阶段 | 目标与变更 | 实跑结果 | 后续 |
| --- | --- | --- | --- |
| V0 | 先检验日极值丢失暖时段长度的风险。构造同样 4–24 °C 的两条 25 点路径，一条短暂到顶，另一条长时间维持 24 °C。 | `probe.py` 一分钟中点积分给出 0.75000 与 9.08333 °C·d。单三角均给 4.50000，单正弦均给 4.66585。原始输入在程序里，输出在 `evidence/v0.txt`。 | 接入独立日极值、真实小时测温、整日覆盖判定。 |
| V1 | 交付上述 CSV 到日表及区间结算的流程，并用真实缺测、跨阈、等温和午夜边界验证。 | 实站 14 天中有 13 天可配对，单正弦累计偏差 −3.047 °C·d。9 项测试通过，含 46 组解析结果与独立数值求积比较，容差 0.000002 度日。运行输出见 `evidence/v1.txt`、`evidence/tests.txt`。 | 待独立评审。样本限单站两周，小时之间的短时冷热峰值仍会影响近似；可用同站五分钟记录直接测量这种误差。 |

验收可复跑上方三条命令，并核对 `evidence/days.csv` 的 5 月 6 日。该行应显示 22 个有效小时、缺点 22、小时积分为空；前后两天均有 24 个有效小时。单输入路径分别见 `evidence/daily-only.txt`、`evidence/hourly-only.txt`。
