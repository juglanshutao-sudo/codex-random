# 河流基流分割台

将测站逐日总流量拆成估计基流与快流，并导出每个转折点的判据。Difficult Run 的 2002 水年有 365 个日均观测。在默认参数下，10 月 9 日至次年 9 月 21 日的 348 天得到分割，两端 17 天保留观测值。支撑区间的基流指数为 **0.471094**。

![Difficult Run 日流量和估计基流](examples/water-year-2002/hydrograph.svg)

## 运行

Python 3.10+，只依赖标准库。打开本目录，运行以下命令。输出目录应为新路径。

```sh
python baseflow.py examples/difficult-run.csv my-water-year
python baseflow.py examples/difficult-run.csv summer --station USGS-01646000 --start 2002-06-01 --end 2002-08-31 --block-days 5 --factor 0.9
python verify.py
```

- [逐日结果](examples/water-year-2002/daily.csv)保留日均总量、估计基流、快流、插值支点、限幅标志与原质量标志。
- [逐块判据](examples/water-year-2002/blocks.csv)保留最低日及流量、左右最小值、中央缩放值和是否用作支点。
- [汇总](examples/water-year-2002/summary.json)记录参数、观测覆盖、可估天数及体积。基流指数 BFI 为同一支撑期估计基流体积 / 实测总流体积。
- [过程图](examples/water-year-2002/hydrograph.svg)可直接用浏览器打开。横轴为观测日期，纵轴为立方英尺每秒。断点外仅显示实测总流。

## 检查分块起点会改变多少结果

同一套五日块可以从连续观测段的第 1、2、3、4 或 5 天开始。使用同一份文件和固定因子，运行全部五种起点。需要核查某个结果的转折判据时，用相同偏移量单独导出。

```sh
python baseflow.py examples/difficult-run.csv comparison --compare-phases
python baseflow.py examples/difficult-run.csv offset-three --phase 3
```

真实站点有 **344 个日期在全部五种起点下均得到基流估计**。只在这 344 天上计算，各相位 BFI 为 **0.465777 至 0.475763**，最大差 0.009987。逐日差异最大的日期为 2002-06-25，估计基流从 10.869 到 17.500 ft³/s。可据此回看该日相邻的转折点。

| 偏移天数 | 各自有支撑的天数 | 共同日期 BFI |
| ---: | ---: | ---: |
| 0 | 348 | 0.468876 |
| 1 | 348 | 0.465777 |
| 2 | 348 | 0.468739 |
| 3 | 348 | 0.475763 |
| 4 | 344 | 0.475461 |

[相位汇总](examples/water-year-2002/phase-summary.csv)中的 `own_bfi` 使用各自可估的日期，`common_bfi` 使用所有相位均可估的日期。汇总列出两种覆盖口径的天数与共同期体积，首末日期之间仍可能存在缺口。[逐日相位表](examples/water-year-2002/phase-daily.csv)给出各相位估计、当天支持的相位数，以及共同日期的最大/最小/极差。缺乏共同支持时相应格为空。所有相位采用相同日期但总流量为零时，比值为空。范围表达分块起点带来的结果差异，统计置信区间需要另行建模。

偏移量取 0 至 N−1，每个连续段各自重新起算。单跑的跳过前缀列于 `blocks.csv` 的 `leading_partial`，前缀仍保留在日表。对照的 CSV 列数随 N 增加，至少需要一个块长度的日历范围。默认单跑仍写四个原有文件，`--compare-phases` 加入两张对照表。

## 导入自己的站点

在 [USGS 日值下载](https://api.waterdata.usgs.gov/download)选择站点、Discharge 00060、Mean 00003，导出 CSV。必需字段为 `monitoring_location_id,parameter_code,statistic_id,time,value,unit_of_measure`。日期为 ISO 年月日。保留 CSV 中的前导零和 `ft^3/s` 单位。可选 `time_series_id,approval_status,qualifier`。其他参数和统计量的行会被过滤。多站文件用 `--station` 选取，一次分析只接受一个测站的单条序列。空值和遗漏日期会标出。重复站日、负数、非有限值或不符的单位会报错。输入不会改写。

日期筛选两端均包含。指定日期可向原始数据外延伸，此时导出的空日体现选区覆盖。每次截取都从所选范围的首个连续有值日重新开始划块，故改变起日会改变结果。输入中存在估算或暂定数据时，以所给数值计算并保留标志。

## 如何读分割结果

1. 每段连续观测从首日开始，按 N 日分为不相交的块。每一完整块取最早的最低日。尾部不足 N 日标记 `partial`。
2. 有完整左右邻块时，若本块最低流量 × 因子严格小于**两个**相邻块的最低流量，本块被标为 `turn`。两端没有完整邻块则标 `edge`。不符合判据时记 `pass`。严格不等式会影响持续为零的区段。
3. 两个支点间按日历距离线性插值。估计基流最多为当日实测总流，超出的日期记 `clipped=True`。快流取实测总流减基流。单独一个支点不构成插值区间，日表保留 turn 标记，基流和快流两栏留空。缺日、空值、首末支点外均不外推。
4. 体积按日均立方英尺每秒乘 86,400 秒累加。汇总的两项体积都只使用可估日期。支撑区间无正总流量时 BFI 为 JSON null。极短输入仍得到缺口、日表和空支撑说明。

图形分割依赖分块长度、起日及阈值。BFI 是此方法与所选记录下的经验估计，不能直接解释为实测地下水补给量。采样节奏为日均，反向径流与不规则时步超出当前模型。

## 证据与版本

[V0 探针及输出](evidence/v0-output.json) · [V3 全流程验证](evidence/v3-checks.txt) · [独立反例重放](evidence/v3-review-replay.txt) · [研发记录](evidence/iterations.md) · [参考、需求与开放样本](evidence/references.md)

```sh
python evidence/v0_probe.py
python verify.py
```

### V2 分开记录转折与插值支撑

在缺口分段中，即使仅出现一个合格转折，逐日表仍保留 `turn`，图上以空心圆标识它。该日基流和快流为空，不纳入 BFI。汇总分别记录 `linked_turns`、`isolated_turns`。水文过程图标出中间月份和实测最大流量的日期；并列最大时标出最早一天。示例可从图中 2002-04-28 的 578 ft³/s 定位到逐日表。参见[独立问题与复现](reviews/p08-v1.md)。
