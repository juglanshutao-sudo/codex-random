# Service Almanac · 公交服务日核查

把同一版 GTFS ZIP 中的两个日期放在一起，查出哪些线路增减了始发班次、哪些服务编号发生了日历例外，以及有多少首站发车实际落在另一个民用日期。面向维护节假日时刻表的编辑和需要复核发布数据的交通规划人员。入口是离线命令行。

## 第一次运行

需要 Python 3.11 或更新版本和系统 IANA 时区数据。示例 ZIP 已随项目提供。从本目录运行：

```sh
python -B almanac.py examples/cairns-20261201.zip 2026-12-04 2026-12-25
python -B almanac.py examples/cairns-20261201.zip 2026-12-04 2026-12-25 --format csv --output routes.csv
python -B almanac.py examples/cairns-20261201.zip 2026-12-04 2026-12-05 --route 110N-33 --format ledger --output night.csv
python -B almanac.py examples/cairns-20261201.zip 2026-12-04 2026-12-25 --format drivers --output calendar.csv
python -B -m unittest discover -s tests -v
```

第一条比较凯恩斯的普通星期五与圣诞节星期五。服务日始发 **721 → 429**，运行线路 **23 → 16**。普通星期五的两班夜车在 GTFS 时间 24:00 以后始发，所以当天民用日期内始发 **719** 班，圣诞节为 **429** 班。表中 `C143-33` 减 48 班，`143W-33` 加 20 班。如要查看一班夜车的归属，第三条命令导出的 `start`、`service_day`、`report_day` 和 `carry_in_low` 显示它从哪天计入哪天。[真实运行报告](evidence/cairns-christmas.txt) · [线路明细](evidence/cairns-routes.csv)

## 读报告

| 指标 | 计算口径 |
| --- | --- |
| service | 该服务日生效的行程在首站的始发次数 |
| late | 其中标作 GTFS 24:00:00 或更晚的始发次数，保留原服务日 |
| civil | 在机构时区内，这个本地日期从午夜到下一次午夜之间的始发次数 |
| carry_in | 本民用日内起程，服务日为其他日期 |
| carry_out | 属于本服务日，实际起程落在其他民用日期 |

比较方向为 B 减 A。确定时刻的计数满足 `civil = service − carry_out + carry_in`。看日期范围提示，超出发布范围的零条记录不能断言真实停运。每个 `weekly` 为按星期和起止日期启用，`added` 或 `removed` 为这个日期的显式例外。结果保留原始 ID，即使多个 ID 的显示名一样。输出与输入同路径会报错，校验失败时原有输出仍可重开。

- 默认文本给出全网、日期例外和逐线路变化。若一条线路的频率窗口可能零发车，运行线路数显示下限和上限。可用 `--route` 按原始线路 ID 筛选。
- `--format json` 输出含源 ZIP 的 SHA-256、时区、两天数值、日历规则与线路差异的结构化报告。`service_routes_range` 给出运行线路数区间，`service_routes` 保留可能运行的线路数量上限。
- `--format csv` 输出线路 × 日期的确定班次、估计上下界和差值，两天均无始发或迁入的线路省略。
- `--format ledger` 输出确定行程或频率窗口的证据行，保留行程 ID、服务 ID、规则、服务日期、比较日期和各指标贡献。`local_first` 与 `local_last` 记录含 UTC 偏移的本地时间。固定班次两值相同，确定频率窗口给出实际首末班，非确定窗口给出可能的最早和最晚边界。单个频率模板可有多行；重复比较同日时只输出一份证据。

- `--format drivers` 导出每条线路与服务编号在当天的周历基数、应用例外后的数量和例外单独造成的差值。凯恩斯圣诞节的周历基数为 1,442 班。四个周历服务被移除，另加入 429 班，例外净差 −1,013。与 12 月 4 日有效班次相比则少 292 班。两种差值回答不同的问题。[例外变动明细](evidence/cairns-calendar-drivers.csv) · [夜车本地起程时间](evidence/cairns-night.csv)

## 机制和边界

从 `calendar.txt` 两端都包含的日期范围与七个星期标记求出基础服务，再以 `calendar_dates.txt` 显式记录覆盖。支持只用例外定义所有服务的 feed。读取未排序的 `stop_times.txt` 时逐个行程保留数值最小的 `stop_sequence`；跨午夜的途经站不会单独增加始发次数。民用日转换使用机构时区的当地正午减去 12 个实际小时作为 GTFS 零点，随后加上时刻中的秒数。按最大时刻寻找可迁入日期，支持 48 小时以上的时刻和夏令时切换。发生过午夜回拨或整日跳过的地区，工具从 IANA 时区逐秒重建异常民用日期的所有 UTC 区间，然后对首站时刻和频率窗口分别求交。

`exact_times=1` 的窗口使用首车时间，并在开区间右端停止，按整数算术准确计算每个窗口内始发次数。`exact_times=0` 或留空只规定车距。报表将它们单独计为 `headway_min` / `headway_max`。本工具假设每个窗口内按标称车距运行，起始相位可在一个车距内变动；长度为 L 秒的交集给出 floor(L/h) 到 ceil(L/h) 的范围。若时区回拨使同一民用日期包含互不相连的区间，计算会在这些区间中共用同一窗口相位，再求上下限。它是基于所声明模型的计划数量估计。实际出勤次数和发车时刻需要运营观测。不同日期的差值用保守区间。误差受窗口共享条件影响，各项区间端点不能当作一张精确运行表相加。

面向具有可识别时刻的定线始发。所用表为 agency、routes、trips、stop_times、calendar 和/或 calendar_dates，选读 frequencies 和 feed_info。未定时的按需首站、矛盾的重复例外、重叠的频率窗口和断开的服务引用会得到错误信息。本工具核查静态排班，无法从该文件推断当日的实际出车、临时停运或载客量。

## 需求依据和参照

2026-12-01 查阅 N-CATT 的 GTFS 数据质量手册第 7 页。手册记录过 Labor Day 实际停运却仍有班次的例子，也要求用日历替换核对缩减服务。这里直接观察到的是维护者的质量核查工作；本项目据此推断，能按日及线路追查源记录的离线报表可以减少手工联表步骤。未测量节省的工时。[N-CATT 核查手册](https://n-catt.org/wp-content/uploads/2025/09/GTFS-Checklist-Final.pdf)

| 查看的参照 | 对齐的能力与范围差异 |
| --- | --- |
| [GTFS Schedule 规范](https://gtfs.org/documentation/schedule/reference/) | 阅读 calendar、calendar_dates、stop_times、frequencies 和服务日定义。按它区分首站、日期例外和 24+。只校验计算涉及的字段。 |
| [tidytransit 服务模式实例](https://r-transit.github.io/tidytransit/articles/servicepatterns.html) | 查看作者使用纽约 MTA 子集推导服务日期的流程。这里保留单日 service_id 证据，可查两天的线路原因；未提供它的长周期服务模式分类。 |
| [Transitland Departures](https://www.transit.land/documentation/rest-api/departures) | 阅读按实际日期查询车站离站的接口文档。这里同时报告民用日与服务日首站口径；Transitland 也覆盖沿线车站和实时数据。 |

责任人 `/root/p06`，登记目录 `service-almanac--f33702--p06`。复验标准包括上面的凯恩斯实测、两日线路 CSV 汇总、24/48 小时边界、夏令时、频率窗口和非法输入保留已存结果。[数据署名](examples/SOURCE.md) · [迭代记录](docs/stages.md) · [独立评审与复验](docs/independent-review.md)
