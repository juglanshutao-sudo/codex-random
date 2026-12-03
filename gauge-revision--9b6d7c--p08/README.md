# 水文站率定换版复算簿

给水文资料整编员的离线命令行工具。比较同一站“原来如何推流”和“修订后应如何推流”两套历史安排，把有数值变化的采样时段列出来。逐笔结果同时给出两版表号、上下水位格点及格点流量，可直接拿着原表复核。

先看一份可直接交接的[影响复核单](evidence/v3-handoff/impact.md)。教学站 001 的新版在 05:00 沿用同一表号并另起生效期。表中列出了两次交接、三处缺行及两段下降记录，每笔结果都能追回输入文件的行号。

## 五分钟复算

在本项目根目录运行。需要 Python 3.9 或更新版本，仅使用标准库。为每次运行选择一个尚未存在的输出目录。

```sh
python3 gauge.py --station 01010000 --timeline examples/demo/timeline.csv --observations examples/demo/observations.csv --cadence-minutes 60 --out demo-result
```

打开 `demo-result/affected.csv`，三个区间的起讫采样时刻分别为 UTC 02:00–04:00、08:00、10:00–11:00。最大变化在 04:00，从 105 增至 115 ft³/s。12 条水位共 6 条变化、3 条相同、3 条无法比较。09:00 没有观测，所以 08:00 和 10:00 分属两个区间。

打开 `samples.csv` 的 02:00 行。它恰好落在换版起点，水位 0.515 ft 介于 0.51 和 0.52 ft 之间。原版 82、85 取中点为 83.5，修订版 83、87 取中点为 85，增加 1.5 ft³/s，约 1.80%。01:00 的同一水位两侧都用 5.0，差值为零。05:00 修订表到 0.60 ft 截止，原版仍可取值，差幅留空。06:00 有时间戳但缺水位，12:00 已过修订表的排他终点。

示范原表取自美国地质调查局（USGS）手册。示范修订表、时段和逐小时水位均为教学构造，方便手算。真实测次 320 的 4.00 ft 水位超出节选，复算应保留一条 `outside` 记录。转换来源及当地时间假设见 [实测输入说明](examples/field-check/README.md)。

```sh
python3 gauge.py --station 01010000 --timeline examples/field-check/timeline.csv --observations examples/field-check/observations.csv --cadence-minutes 60 --out field-result
```

## 做一次交接期对账

```sh
python3 -B gauge.py --station 001 --timeline examples/handoff/timeline.csv --observations examples/handoff/observations.csv --cadence-minutes 60 --start 2000-01-01T00:00:00Z --until 2000-01-01T10:00:00Z --case-id T-001 --reason '教学案例：复核低水段率定与05时的责任交接' --recorded-at 2000-01-03T09:00:00Z --out handoff-result
```

打开 `handoff-result/impact.md`，从“生效期交接对账”核对每一段的应有、实到和缺行笔数。05:00 落在交接段 P03，对应水位文件第 3 行、时段表第 5 行，仍用 b.csv。06:00 两表均超上限，07:00 有行但空水位，09:00 缺行。三者在交接簿中的处置不同。案例编号、复核缘由和记录时间可选，未给出时复核单留明“未填写”。示范日期和缘由为教学构造。

以 `--start` 为预期网格原点，省略时取最早到样时刻。未给 `--until` 则截于末笔观测之后的第一个网格时刻。换版前后的样本沿用同一个采样网格。时区偏移先转 UTC，再划分时段。若需观察首末空档，应明确提供两端。已知站点的有界空窗仍输出可对账的缺行段。工具假设选定窗口内的名义采样间隔恒定，采样制度改变时请分窗处理。

## 换成本站的资料

1. 从每份已知适用域的展开率定表导出两列 `stage,flow`，依水位严格递增，保留原有的全部展开行。直接复制示例文件的表头，避免表格软件吃掉站号开头的零。
2. 在 `timeline.csv` 逐段列出当前和修订后的历史安排。选定换版时刻后，把新安排前段的 `until_utc` 和后段的 `from_utc` 填为同一时刻。每份安排均可有多个不同生效期，也可有空档。每个生效期含起点、排终点。相同站号、同一安排的生效期不能重叠。
3. 在 `observations.csv` 填入原始水位，保留空白缺测。输入同一站水尺基准，采用各表约定的输入水位；当水位与表已经包含相同偏移时，先核实适用组合。程序对已含偏移的表直接查表，额外的 SHIFT 列会触发错误。
4. 用 `--station` 选择站号，以 `--cadence-minutes` 指定采样间隔（正整数分钟）。可用 `--start` 和 `--until` 选择独立的复核时间窗，例如 `--start 2000-06-01T02:00:00Z --until 2000-06-01T05:00:00Z`。时间均需显式时区。结果统一输出为 UTC。

| 输入 | 字段与有效值 |
|---|---|
| 时段表 | `station,edition,rating,from_utc,until_utc,table,form,stage_unit,flow_unit,datum`。edition 为 old 或 new；rating 为内容明确的表号，每个实际修订使用独立标识；table 为相对于时段表的 CSV 名称或子目录路径。 |
| 表形态 | `expanded_base` 适用于水位可直接查基础表的时段；`expanded_shift_adjusted` 适用于已包含偏移的展开表。基础表若仍需随时间变化的偏移，须先准备好对应时段的最终展开表。 |
| 单位与基准 | 水位 ft / m，流量 ft3/s / m3/s。datum 填本站的水尺基准标识；同站两版单位与基准完全一致。工具按原单位计算。 |
| 水位表 | `station,time,stage,stage_unit,datum`。同站同一绝对时刻至多一行，可以乱序。stage 留空表示缺测。可用固定小数，最多 40 个字符。 |
| 时间 | 带秒的 ISO 日期时间，使用 Z 或数值偏移，可含最多 6 位小数秒。时段表使用有界的起止时刻。 |

## 读结果

| 文件 | 复核方式 |
|---|---|
| impact.md | 可交接的独立复核单，含复核缘由、参数与时间、各生效期对账、变化时段、待查空档及明细链接。 |
| coverage.csv | 任一版开始或终止均分段。以时段表行号区分同名表的多次交接。每段应有 = 格上已到 + 缺行，收到 = 格上已到 + 偏离网格 = 变化 + 相同 + 无法比较。空水位、越界和无适用版次的原因列可重叠。 |
| gaps.csv | 只列预期网格上缺少时间戳的连续段。按交接期截开，首末字段均为实际缺失的网格时刻。格外样本不补齐缺行。 |
| samples.csv | 每条已选水位一行。两个前缀 old / new 各有表号、表形态、查表状态、流量 q 和两组格点 h_lo / q_lo、h_hi / q_hi。恰好命中格点时两组相同。outside、no_rating 或 missing_stage 均留标，另一侧若有值便保留。source_row、old/new_timeline_row 和 old/new_table 追溯源行与表文件；domain_min / domain_max 是当时的有效域，outside_direction 指 above / below。 |
| affected.csv | first_utc、last_utc 为首尾已观测的变化样本（两端都含）。相邻样本必须相隔指定间隔且两侧均在同一适用期。缺样、版本边界、无法比较和零差都截断时段。samples 是观测数。peak_delta_q 在绝对变化最大处保留正负号，并列取最早。peak_magnitude_q 单列绝对幅值。 |
| summary.json | 样本数、三类计数、时段数和全局最大变化时刻；无变化时 peak_change 为 null。sha256 可与当时使用的源文件逐一核验。 |

两份支持表的水位范围可以不同。表内采用相邻行线性插值，保留 `method=expanded_adjacent_linear`。差值为新流量减原流量，百分比等于 100 × 差值 / 原流量。原流量为零时，`pct_status=zero_base`，百分比留空，绝对差仍输出。比较、筛选和峰值排序使用有理数，循环小数以 50 位有效数字写出；流量报告精度须按站务规则另行取舍。

本站工具用于核对有观测的时刻。输入很大的逐分钟多年记录可按站、按时间窗分段处理；跨分段的连续时段需另行合并。是否达到正式修订标准仍需另核相关测流的不确定度。现有示范以样本计数验证减少的逐笔查找，不含现场计时研究。

## 复核和版本记录

```sh
python3 v0/probe.py
python3 -B -m unittest discover -s tests -v
```

[问题与验收承诺](SCOPE.md) · [V0 风险试算](v0/README.md) · [V1 实测记录](evidence/V1.md) · [V2 峰值修正](evidence/V2.md) · [V3 交接对账](evidence/V3.md) · [参照及差异](REFERENCES.md)
