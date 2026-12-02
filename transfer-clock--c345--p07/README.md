# 换乘余量账

同一辆车在 08:02 抵达 Cairns Central，另一辆车在隔壁站台 08:03 发车。按维护人员设定的 5 分钟换乘门槛，排班少给了 240 秒。这个命令行工具把指定到达站、出发站和时间段的每个候选列出来，方便公交数据维护人员找回源时刻表里的两行，判断哪些衔接需要复查。

## 先看一份真账单

在本目录运行，下例使用随附的 2014 年凯恩斯历史时刻表。只需 Python 3.10+ 标准库和系统 IANA 时区库，本次实测 Python 3.12.14。

```sh
python3 audit.py samples/cairns-2014.zip --date 2014-06-02 --from-stop 750245 --to-stop 750246 --start 08:00:00 --end 08:20:00 --window 600 --assume-min 300
```

3 次到达共有 7 个候选；5 个低于门槛，2 个满足。两辆车同在 08:18 到达也各有独立的车次 ID。用 `--format csv` 获取日期、线路、车次、服务 ID、停站序号、秒数和规则出处，用 `--format json` 同时保留上下客站名、时区、到达数以及排除记录数。完整账单见 [逐行 CSV](evidence/v3-cairns.csv)。在 6 月 9 日重复同一查询，节假日例外移除工作日服务、增加星期日服务，只有一次到达，08:19 到 08:28 有 540 秒。[节假日结果](evidence/v3-holiday.json)

## 复查方法

1. 将第一个参数换成自己的 GTFS ZIP 或解压目录。ZIP 内的表应位于顶层。先在 stops.txt 找到两个实际站台的 stop_id；相同 ID 可审计同站换乘。
2. `--date` 是到达车次的**服务日期**。`--start`（含）、`--end`（不含）是该服务日时钟，可填 24:04:00 等大于等于 24 点的值。服务日原点按机构时区的当地中午往前推 12 个实时时钟小时。查找出发时分别加载相关服务日，叠加 calendar_dates 的增开/停开，在统一时间轴上连接。同一服务日同一车次不能和自身换乘。
3. `--window` 按秒指定每次到达后最多等多久，上界包含在内，默认 900 秒，最大一天。有到达却找不到候选会留一条 `no_departure`，零次到达则给空结果。这里只查计划到达时刻及之后发车的候选。
4. 工具匹配站点或父站和指定车次、线路的有向规则。按规范，从高到低依次为双车次、车次与另一侧线路、单车次、双线路、单线路、纯站点。最高层多条规则输出 `ambiguous`；`transfers.txt#N` 指含表头的 CSV 记录号。查看该记录可追溯判定。[GTFS transfers.txt](https://gtfs.org/documentation/schedule/reference/#transferstxt)
5. `wait_s` 是出发减到达；`slack_s` 是等待减最低门槛。类型 2 采用发布者给出的秒数，余量为 0 即满足。类型 1 标记 `timed`，类型 3 标记 `forbidden`，类型 4/5 标记 `review_linked_trips` 供人工复核。这些情况不给数值余量。类型 0 或缺规则，默认 `unknown_minimum`；`--assume-min` 指定审计门槛并在规则后标记 `/assumed`。真实样本没有 transfers.txt，其中 300 秒是演示假设。
6. 正常定时班次中排除起点下车、终点上车和禁止或需预约的上下车。时间为空或采用 frequencies.txt 班距模板的记录也排除，JSON 给出所选站台在全 feed 中的排除计数（尚未筛服务日）。输入应先经过标准的 GTFS 格式校验。设施可达性、站间步行和实际延误需要其他观测；账本里的负数表示按所选门槛少了几秒。

## 需求与参照

加州交通厅的数据指南要求机构尽可能在 transfers.txt 描述换乘，特别是约定接续；维护团队需要能对着班次确认该条规则会作用在哪一班。悉尼都会区的公共交通服务规划指南也把时刻衔接和候车时间纳入班次规划。这里以公开规范和实际用例作为需求来源，尚无一线调度人员试用数据。[Caltrans 数据指南](https://dot.ca.gov/cal-itp/california-transit-data-guidelines-v4_0) · [Transport for NSW 指南，表 14](https://www.transport.nsw.gov.au/sites/default/files/media/documents/2017/integrated-pt-service-planning-guidelines-sydney-metro-dec-2013.pdf)

| 已查阅参照 | 从中追赶的能力 | 当前差距 |
|---|---|---|
| [OpenTripPlanner 2.7 站内导航](https://docs.opentripplanner.org/en/v2.7.0/In-Station-Navigation/) | 该文用 Oslo 和 Südkreuz 解释换乘通路和额外缓冲。此工具明确区分规则门槛与用户假设。 | 只比较指定的两站，不建道路或站内路径图。 |
| [MobilityData GTFS Validator 规则表](https://gtfs-validator.mobilitydata.org/rules.html) | 按具体规则报告可定位问题；账本保留来源车次、停站序号和 transfers 记录号。 | 校验器能做跨表外键等整库质量检查；这里仅检查与一次审计相关的部分。 |
| [GTFS Kit](https://github.com/araichev/gtfs_kit/tree/107450ba786bac093c216acaa633f4965671d1da) | 追赶可复现的 feed 分析。实际读取该版 data/cairns_gtfs.zip，直接用两天的服务与停站记录核算。 | GTFS Kit 支持网路统计和空间分析；这里只提供车次对账与三种输出。 |

比较基于文档、规则目录及实际读取的公开数据，未跑三套系统的速度对比。

## 验收与演进

```sh
python3 verify.py
python3 evidence/v0.py
python3 audit.py samples/night --date 2025-01-03 --from-stop A --to-stop B --start 24:00:00 --end 24:05:00 --window 300 --format json
```

[预定失败实验](evidence/goal.md) 和 [V0 输出](evidence/v0.txt) 固定了周五 24:04 抵达、周六 00:07 出发的手算结果。当通用规则要求 300 秒而车次专用规则只要求 120 秒时，结果为 60 秒余量。V1 才引入 GTFS CSV/ZIP、日历例外、规范规则匹配、反向查询边界和可导出账本。[跨日逐次记录](evidence/night.json) 中有同服务日 24:08 发车、次服务日 00:07 发车和 00:09 禁止换乘三个对照。verify.py 同时检查真实源包哈希、具体七笔结果、真实假日、时间窗边界、同优先级冲突、缺规则和班距排除。[V1 原始验收输出](evidence/v1-verify.txt)

## 联程与中途换乘的复核

在终点留在原车上属于类型 4，类型 5 表示乘客应下车再上车。两者指定两趟车；只有到达事件为前车最后一个停站、出发事件为后车第一个停站，才会进入联程复核。若规则填写了具体站台，则还要匹配其 ID。工具读取每班完整停站序列，按数值序号定首末。即使同车多次停靠同一个站台，也能区分中途与端点。[GTFS 联程规范](https://gtfs.org/documentation/schedule/reference/#linked-trips)

```sh
python3 audit.py samples/linked --date 2025-01-03 --from-stop HUB0 --to-stop HUB0 --start 24:00:00 --end 24:06:00 --window 300 --explain
```

在这份人工回归样本里，两班车在 HUB0 连接。IN 的服务日期是 1 月 3 日，终点序号 3；NEXT 在 1 月 4 日例外增开，起点序号 0。日期不同，两次停站实际仅隔 60 秒。改动查询站点即可重放下表。

| 到达 / 出发站 | 实际序号 | IN → NEXT 的判定 | 逐次输出 |
|---|---|---|---|
| HUB0 / HUB0 | 3 → 0 | 60 秒，类型 4 的首末端联程 | [端点](evidence/v3-linked-terminal.txt) |
| A / B | 2 → 1 | 180 秒，父站下限 300 秒，余量 −120 秒 | [两侧中途](evidence/v3-linked-mid.txt) |
| A / HUB0 | 2 → 0 | 120 秒，未发布普通换乘门槛 | [仅到达侧中途](evidence/v3-linked-from-mid.txt) |
| HUB0 / B | 3 → 1 | 120 秒，未发布普通换乘门槛 | [仅出发侧中途](evidence/v3-linked-to-mid.txt) |

V1 曾把 A / B 判为类型 4，由此掩盖 120 秒的缺口。[修正前原始结果](evidence/v1-midroute-bug.csv) V2 修正了规则适用位置；V3 的 CSV、JSON 和文本 `--explain` 公开匹配证据。两侧的 `*_record` 是 stop_times.txt 记录号（含表头），`*_calendar` 是该服务日生效的日历或例外记录。把 `arr_stop/arr_seq` 与 `arr_terminal_stop/arr_terminal_seq`、`dep_stop/dep_seq` 与 `dep_origin_stop/dep_origin_seq` 核对即可解释是否在端点。CSV 和 JSON 另带 UTC 时刻，可以直接相减复算等待。真实样本首笔来源为第 12197 和 14301 条，分别为澳洲当地 08:02 到和 08:03 发。验收程序回查全部七笔的十四个源记录，另外覆盖类型 5、显式端点、同站重复停靠、相同和不同服务日。[V3 全部验收输出](evidence/v3-verify.txt)

工具只对两端同时存在常规上下客停站记录的候选做上述审计。纯直通、不允许上下客的事件和班距模式不会进入候选；`review_linked_trips` 仅说明发布规则匹配到计划端点，车辆运用、临时调整、多车编解组和实际乘车情况须另行核实。

## 数据与许可

`samples/cairns-2014.zip` 为 Queensland Department of Transport and Main Roads, TransLink Division (qconnect) 发布的凯恩斯历史班表。随附 GTFS Kit 固定提交里的原 ZIP，未改动数据。发布方目录标注 Creative Commons Attribution 4.0。历史时刻仅用于复核示例。SHA-256 为 `ff39d3763a105ae9cdb7a819d3c3350195d2e34ee95e322652e516a1d3d037cc`。[数据发布方与许可](https://www.data.qld.gov.au/dataset/general-transit-feed-specification-gtfs-translink/resource/9850f8e5-f572-4de7-97c5-84d45526f9bd) · [归档原件](https://raw.githubusercontent.com/araichev/gtfs_kit/107450ba786bac093c216acaa633f4965671d1da/data/cairns_gtfs.zip) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

原创代码、说明和 `samples/night`、`samples/linked` 人工边界样本采用 [MIT 许可](LICENSE)。从凯恩斯源数据计算出的账本沿用上述数据署名。运行时只调用 Python 标准库，无网络调用或第三方 Python 依赖。

[独立初审、修正与冻结版本复验](review/README.md)
