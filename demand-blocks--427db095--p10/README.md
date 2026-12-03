# 需量时段复算

从本地 Green Button XML 找出完整固定计量块中的最大平均功率。先向供电方确认本次核对使用的电表、块长及块界。例如半小时块界为 UTC 整点、半点，原点可填 1970-01-01T00:00:00Z。原点只确定边界相位，文件可早于或晚于原点。

## 运行

Python 3.11+，只用标准库；在 Python 3.12.14 验证。命令在项目目录运行。

```sh
python3 -B demand.py examples/green-button-nine-days.xml meters
python3 -B demand.py examples/green-button-nine-days.xml audit --minutes 120 --origin 2014-01-01T05:00:00Z > report.json
python3 -B check_sample.py examples/green-button-nine-days.xml report.json
python3 -B test_demand.py
```

该公开样本只有一块电表，记录间隔为一小时，所以示范选两小时窗口。在实际多表文件的 audit 命令末尾加 `--meter 'meters 列出的完整地址'`。对 15 分钟读数复算半小时需量时用 `--minutes 30`。所有链接仅用于匹配本地资源。

## 与账单上的本期实测需量逐项核对

将账单上的计量起止时刻换成带偏移的时间（起点含，终点不含），填入同口径的本期实测 kW。下面的离线例子假定对照值是 1.37 kW，账期缩至四小时，便于手算。

```sh
python3 -B demand.py examples/green-button-nine-days.xml statement --minutes 120 --origin 2014-01-01T05:00:00Z --from 2014-01-01T09:00:00Z --until 2014-01-01T13:00:00Z --billed-kw 1.37
```

逐例核查两端是否对齐块界，统计整个账期应有的窗口数（包括文件起止以外的空白），列出全部并列峰及每个峰的原始读数。上例两块齐全，实测 1.365 kW 与输入差 −0.005 kW。[离线结果](evidence/v3-offline.json)

| verdict | 对账含义 |
|---|---|
| exact_match | 全期窗口完整，最大值与录入值精确相等。 |
| observed_below_statement | 全期窗口完整，最大值低于录入值。 |
| observed_above_statement | 至少一个完整窗口超过录入值，可直接回看其原始记录；若有缺口，真实最大值仍可能更高。 |
| insufficient_coverage | 已观测最大值未超过录入值，但缺读或失效窗口可能隐藏更高值。 |
| no_complete_blocks | 整个账期无完整窗口，输出缺口并退出 3。 |

差值是“已知完整块最大值减录入值”。账单舍入、需量追溯和收费档位由用户根据实际合同另行解释。账期首尾使用各自的实际 UTC 偏移，以覆盖跨夏令时的账期。CLI 复算固定时长窗口。

在同一份商业楼记录上，以假设的 6,100 kW 对照值分别复演两份月度核对单（未取得实际账单）。六月 1,440 个半小时均完整，峰值差为 −35.46 kW；一月应有 1,488 块，缺一块，已知峰为 4,590.04 kW，覆盖不足。重新下载年度输入后可复现：

```sh
python3 -B demand.py commercial.xml statement --minutes 30 --origin 1970-01-01T00:00:00Z --from 2012-06-01T00:00:00Z --until 2012-07-01T00:00:00Z --billed-kw 6100
python3 -B demand.py commercial.xml statement --minutes 30 --origin 1970-01-01T00:00:00Z --from 2012-01-01T00:00:00Z --until 2012-02-01T00:00:00Z --billed-kw 6100
```

[六月记录](evidence/v3-june.json) · [一月记录](evidence/v3-january.json) · [对照年度独立枚举的结果](evidence/v3-period-recheck.txt)

## 如何核对一笔峰值

`ranking` 按平均 kW 降序，同值按起点升序。第一项包含起止 UTC、Wh 合计、kW 和贡献读数。示范的首个峰值是 2014-01-01 11:00 至 13:00 UTC，B1#7 和 B1#8 各 1,365 Wh，合计 2,730 Wh ÷ 2 h ÷ 1,000 = 1.365 kW。`peak_starts` 列出了全部 44 个并列起点。用 `source_blocks.B1` 定位 IntervalBlock 的 self 链接，用 # 后的 1 基序号定位 XML 原行，或在 `readings` 中查看原始整数和区间。

`excluded` 显示残缺块和确切问题。gap 附缺少的半开区间，overlap 附重复覆盖部分，cross_boundary 附触及多个块的原读数，outside_source_interval 表示超出所属 IntervalBlock 声明。出现重叠、跨界或越界时，把每个受影响窗口排除；整块缺读也会留下报告。输出只覆盖从最早到最晚的已知区间及其所在块。没有完整块时仍返回 JSON，进程退出 3；文件、类型或参数无效时向 stderr 报错并退出 2。

## 口径

识别 Atom feed 中以 self 标识的 ESPI 资源。借助 related/up 链接找出所选 MeterReading 的 ReadingType 和源块，同一文件可以含多种单位。仅支持明确声明增量、电能、二次侧电力、正向流、Wh 和倍率的时间序列。以实际 timePeriod 为准，在整数秒半开区间上排序和查连续覆盖。每完整块的平均需量为原始整数和 × 10 的倍率次方 × 3.6 ÷ 块长秒数。排序比较使用有理数，十进制显示保留最多 28 位有效数字。读数质量代码和地方时夏令时费率规则未纳入复算；样本中充满测量块仅说明时间覆盖连续。滑动需量、kVA、需量追溯费率和合同最低需量应按供电方规则另算。

## 实际商业建筑复演

[年度商业楼核对记录](evidence/commercial-year.json) 使用 Green Button Alliance 发布的 EnerNOC Commercial Building #1。105,407 条五分钟记录形成 17,567 个完整半小时，独立的等步长时间戳枚举器对全部完整窗口逐项核算。唯一峰值为 2012-06-18 18:30 至 19:00 UTC 的 6,064.54 kW。起始块缺前十分钟，最后一条原读数超出源块声明范围，两块都列在 excluded。这个演示核对输入数据；用户与供电方的实际账单另需账期及计费口径。

该公开文件头标明 EnerNOC 保留版权，此处仅保留数字结果和来源链接。可用约 27.4 MB 原始 XML 在本机重放：

```sh
curl -fL https://s3-us-west-2.amazonaws.com/technical.greenbuttonalliance.org/library/sample-data/cc_customer_11.xml -o commercial.xml
python3 -B demand.py commercial.xml audit --minutes 30 --origin 1970-01-01T00:00:00Z > commercial-report.json
python3 -B check_sample.py commercial.xml commercial-report.json
```

随附 65 KB 九日标准示例由 EnergyOS.org 按 Apache 2.0 授权，保留原 XML 头和[许可证](examples/LICENSE-Apache-2.0.txt)。[需求、参照和工程记录](evidence/development.md) · [公开样本索引](https://green-button.github.io/samples/)
