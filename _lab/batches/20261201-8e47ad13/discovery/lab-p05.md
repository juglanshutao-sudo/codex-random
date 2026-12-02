# P05 候选｜GTFS 节假日服务日历核对器

**问题与使用人群。** 运营排班或公交开放数据人员在假期前需要判断某路线换用哪个服务日、哪些 trip_id 被换出，并向同事指出原始记录。TriMet 的 2026 年感恩节公告明确区分公交和 MAX 的周日班表、WES 停运与次日公交恢复常规。基于这一真实操作场景，本项目建议提供可离线重跑的查询工具。公告用于证明业务现象，验收另用固定输入，避免把公告解读成对应数据已发布。[TriMet 假日安排](https://trimet.org/schedules/holidays)

**规范与三个工具参照。** GTFS 的 calendar.txt 用包含两端的有效期及七个星期标志定义常规服务。calendar_dates.txt 以 (service_id,date) 为键，1 显式增加，2 显式撤销，亦可单独列举所有运行日。trips.txt 把 trip_id、service_id 与 route_id 相连。服务日可能跨过午夜，frequencies.txt 中一个 trip_id 也可能是重复运行的模板，因此三张表只能核对有效的 trip_id 记录和计划服务日。[GTFS Schedule Reference](https://gtfs.org/documentation/schedule/reference/)

1. MobilityData 规范验证器提供重复键和缺表等 CSV 诊断，借鉴其文件名与行号定位。此处的交付重点是某日期服务怎样变化。[Canonical GTFS Validator](https://gtfs-validator.mobilitydata.org/rules.html)
2. tidytransit 将日期与 service_id 展平，教程展示按日数 trips；采用同一分析单位，增加双侧依据与末端路线范围，便于排班人员复核变化。[Service Patterns and Calendar Schedules](https://r-transit.github.io/tidytransit/articles/servicepatterns.html)
3. gtfstools 的 get_active_services 给出单日生效语义和日期增删，作为独立语义参照。项目还需揭示相邻日总数相同却换了一整套 trip_id 的情形。[gtfstools 手册](https://cloud.r-project.org/web/packages/gtfstools/refman/gtfstools.html)

**最小交互。** 命令行读取解压目录或标准 GTFS ZIP 中的必要 CSV。查询日期区间即可得到每日有效服务与 trip_id 数量，再比较指定两个日期，并逐项追溯 service_id 的星期、日期范围、例外类型与文件行号，可以按 route_id 筛选。保留有前导零的标识及 CSV 引号。区分“该数据中无有效记录”与实际停驶。有效期以服务日期表示，越过午夜的实际到站时间留给其他数据。文本和机器可读 JSON 输出分享同一计算结果。

**难点和验收。** 官方示例让 2006-07-03、04 的 WD 与 WE 互换。用相同规则加一个独立的合成 trips 表，给同一路线的 WD / WE 各设两个不同 trip_id；比较 7 月 4 日和 5 日，净变化为零，新增与移除各两项，保留两个日期的规则源行。同一日逐项解释既覆盖例外，也覆盖星期不生效与超有效期。有重叠例外不得按文件顺序悄悄选一条。验收还覆盖无 calendar.txt 的仅枚举数据、日期范围端点、闰日、从未被 trips 引用的 service_id、非法日期、重复主键、悬空 service_id、目录和 ZIP 两入口结果一致。所有演示和断言可离线执行。[GTFS 官方示例](https://gtfs.org/getting-started/example-feed/)

**不同备选。** 离线 EPUB 出版前目录与锚点核对器，读取 OPF manifest、spine 和 EPUB 导航文档，沿目录链接查目标章节及片段 ID，输出可回查文件位置的断链报告。数据模型是出版物内部引用图，使用情境和验证对象均与交通日历不同。

**建议标识。** gtfs-service-audit，Python 标准库。
