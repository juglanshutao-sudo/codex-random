# Rating Reach · 分时段率定复核

给整理测站资料的水文人员。把实测水位与流量、站点率定表、带生效时刻的校正清单放在一起，逐测查看选中了哪张表、加了多少偏移，以及预测和实测相差多少。每个预测都保留所用表的两行坐标和插值权重。程序使用 Python 3.11+ 标准库，全程离线。

## 第一次复核

在项目目录运行以下命令。输出位置的父目录需事先存在。

```sh
python3 rating_reach.py run examples/logan/expanded.json examples/logan/visits.csv /tmp/reach-ledger.json
python3 rating_reach.py csv /tmp/reach-ledger.json /tmp/reach.csv
python3 rating_reach.py verify examples/logan/expanded.json examples/logan/visits.csv /tmp/reach-ledger.json
```

用表格软件打开 `/tmp/reach.csv`（将站号和 id 按文本导入）。JSON 留下表格摘要之外的率定段、修正段、来源、时段边界和 SHA-256。三条实测都进入账本。以 9 月为例，水位 2.41 ft，已移位表的该行给出流量 64.23 ft³/s；实测 66.8，残差 +2.57 ft³/s，约 +3.85%。

| USGS 测次 UTC | 平均水位 ft | 实测 ft³/s | 表给流量 ft³/s | 实测减预测 ft³/s |
|---|---:|---:|---:|---:|
| 2026-08-12 16:37:05 | 2.43 | 66.7 | 67.40 | −0.70 |
| 2026-09-08 22:41:02 | 2.41 | 66.8 | 64.23 | +2.57 |
| 2026-10-14 21:49:11 | 2.60 | 97.0 | 98.40 | −1.40 |

`sh reproduce.sh` 在临时目录重新提取原始测次、与归档账本逐项比对、打开并比对导出的 CSV，然后运行边界测试。可直接检查 [最终运行实录](evidence/v3/full-run.txt)、[公开表账本](evidence/logan-expanded.json) 与 [人工边界账本](evidence/bench.json)。


## 两种率定算法在哪个水位差得最多

将同站两份清单和一个带时区的适用时刻交给 `compare`。第一份须选中已移位 exsa，第二份须选中给出水力偏移的基准表。两者均以站点基准水位为横轴，须有相同率定编号和相同且唯一的非空 RETRIEVED 快照标识。

```sh
python3 rating_reach.py compare examples/logan/expanded.json examples/logan/base.json 2026-09-08T22:41:02Z /tmp/reach-nodes.json
python3 rating_reach.py csv /tmp/reach-nodes.json /tmp/reach-nodes.csv
```

Logan 率定 15.1 的 406 个发布节点全部可比，范围为 1.80 至 5.85 ft。最大绝对差在 2.91 ft。此时显式水力偏移 −0.10 ft，基准表算得 175.2849954 ft³/s，已移位表给出 175.28；**基准预测减发布表为 +0.0049954 ft³/s**。这份归档上全部 406 个基准预测四舍五入到 0.01 ft³/s 均与对应发布值相等。三条现场测次与以上表间对照承担不同验证作用，节点差异不能当作测量误差。[逐节点 CSV](evidence/v3/logan.csv) · [含两份输入与哈希的 JSON](evidence/v3/logan.json)

输入时刻选定同一回放时段；横轴来自发布 exsa 的原始节点。JSON 的 `common_node_ranges` 按连续可比节点列出起点、终点与个数，`outside_nodes` 给出基准或偏移量程外的节点数。没有共同节点时，范围为空、最大差为空，仍保留全部排除原因。最大绝对差并列时显示最小水位及并列个数。两个节点之间的连续极值、跨快照修订和实际历史适用性需要额外资料。

运行 `python3 -B -m unittest discover -s tests -p test_comparison.py -v` 可重做已知异常注入：在合成 exsa 的 1.02 ft 行单独加 2 ft³/s，检查能否在四个共同节点里定位 −2 ft³/s，并验证第五个不可比节点仍可追溯。

## 修改测次和适用期

1. 复制 `examples/bench` 到自己的目录。打开 `visits.csv`，将 `edge` 的实测流量从 12 改为 15；运行 `python3 rating_reach.py run 自己的目录/periods.json 自己的目录/visits.csv /tmp/bench.json`。该行预测仍为 14，残差变为 +1 ft³/s。
2. 打开 `periods.json`。清单针对一个 USGS 站号。每段的 `start`、`end` 带时区，采用左闭右开。把两段的共同边界一起移动到 2020-02-01T00:00:01Z，重算后 `edge` 命中 `before`，同一测次预测变为 11。时段可有空档，重叠则整份清单报错。清单的日期转换成 UTC 后须在可表示的 1–9999 年内。单条测次越过此界会记录 INVALID_TIME，其他测次继续。
3. 替换 `rating`、`stage_correction` 为自己有来源的 RDB 文件，路径相对清单；同步设置站号、水位类型、率定算法和 `source`。在 `source` 中记录生效依据、偏移适用范围和版本。以不同输出名保存每轮结果。
4. CSV 固定七列 `id,station,time,basis,stage_ft,measured_cfs,source`。id 唯一，时刻用含秒和时区的 ISO 8601；水位和流量单位分别为 ft、ft³/s。测次的 `source` 可写现场编号或资料链接，保留原始观测或人工构造的身份。

**手算边界。** 人工站的原水位为 1.005 ft。1 月段仪器修正为零，在 (1.00, 10)、(1.01, 12) 中取中点得到 11。2 月段加 0.01，进入 (1.01, 12)、(1.02, 16) 中点，得到 14。CSV 给出的 1 月 31 日 19:00:00−05:00 即 2 月 1 日 00:00:00Z，恰好命中第二段。

## 从原水位走到流量

| 项 | 使用方法 |
|---|---|
| `sensor_raw` | 输入为仪器原水位，必须给出同站、同率定编号的仪器 `stage_correction` 表（INDEP、CORR、CORRINDEP）。按原水位读带符号的 CORR，得到原水位 + CORR。 |
| `gage_height` | 输入为站点基准上的水位，跳过仪器校正。适合随包的 MeanGageHeight 测次。 |
| `expanded_shifted` | 需要 INDEP、SHIFT、DEP、STOR 密集表（exsa）。按校正完仪器后的水位直接查 DEP。SHIFT 已体现在表中，只写入 `shift_in_table_ft` 说明。 |
| `expanded_base` | 需要 INDEP、DEP、STOR 的密集基准表。清单显式给 `rating_shift`，可以是常数或递增的 [水位, 偏移] 对。用站点水位读水力偏移，加上后查基准表。明确无水力偏移时填字符串 `"0"`。 |
| `single_offset_log` | 仅支持明确声明 logarithmic、单一 OFFSET1、全部为固定点的 STGQ 表。各段在 log(H−OFFSET1)、log(Q) 坐标上线性插值；要求横轴减 OFFSET1 和流量均为正。水力偏移先按上条执行。 |
| `residual_cfs / residual_pct` | 实测减预测，百分比为 100 × 残差 / 实测。零实测保留绝对残差，百分比为空，标记 ZERO_MEASURED。 |

率定表的 RATING_INDEP 须唯一声明 Gage height (ft)，RATING_DEP 须唯一声明 Discharge (ft^3/s)；交换、缺失或冲突均整批报错。密集基准表、exsa 和仪器校正表的自变量须严格递增，相邻水位间距最多 0.01 ft；表内相邻行按线性近似，命中端点直接取该行。Hydraulic shift 与仪器校正各有不同的物理含义。同站原始传感器试算命令如下；其 2.62 ft 输入是人工逆推值。归档 corr 给出 −0.02 ft，得到 2.60 ft；河道偏移 −0.10 ft 后以 2.50 ft 查基准表，计算约 98.401 ft³/s。

```sh
python3 rating_reach.py run examples/logan/sensor.json examples/logan/simulated-sensor.csv /tmp/sensor.json
python3 rating_reach.py run examples/logan/base.json examples/logan/visits.csv /tmp/base.json
```

## 账本和拒绝原因

`periods` 给出时段 id、依据、率定版本和文件名。`rows[].input` 保留源 CSV 值，`trace` 记录两类修正和查表水位；`rating_segment.rows` 是 RDB 数据区从 1 起算的行号，`x` 单位 ft，`y` 单位 ft³/s。`weight` 取 0 到 1；恰好命中单行时两个行号相同。对数法的权重基于对数水位。十进制字符串记录计算精度，报告精度由所用观测与发布表决定。

| 状态 | 排查方式 |
|---|---|
| STATION_MISMATCH / NO_PERIOD | 核对前导零、站号、时区及边界；找有资料依据的时段。 |
| STAGE_BASIS_MISMATCH | 确认原值属于仪器原水位还是已统一基准的测站水位。 |
| CORRECTION_OUT_OF_RANGE / SHIFT_OUT_OF_RANGE / RATING_OUT_OF_RANGE | 查看已完成的 trace 步骤，分别复核仪器校正表、水力修正或流量表的覆盖范围。 |
| INVALID_TIME / INVALID_NUMBER / NEGATIVE_DISCHARGE / MISSING_SOURCE | 修正日期、数值、非负流量或测次来源。 |

单条测次被拒仍输出该行且批处理正常退出。缺列、重复 id、表头或单位冲突、重叠时段属于整批错误，退出码 2；校验失败时既有账本保留。输出通过同目录临时文件一次替换。verify 比较输入哈希、方法、全体测次与输出；编辑过的输入应另存一份新账本。

## 适用边界和资料

适合单站、同一水位基准、单值非递减的水位–流量关系。模型依赖操作员给出的历史生效窗、原料归档及水位基准判断。采集到的当前文件只能证明该快照的内容。本例回放窗起点取表头的上次水力偏移时刻，终点取表头快照时刻按 MST 解读；它是明确记录的试算假设。多偏置、复杂转换率定、回水/潮汐迟滞、负流、时变过渡及官方修订判据超出此版本范围。程序未试图从无模型说明的稀疏点自动恢复曲线。

- **公开样例。** 三张 USGS 10109000 Logan River 原始 RDB 保留完整原始字节与 provisional 声明。三条测次来自同站、同 visit id、同一 UTC 时刻的 MeanGageHeight 与 Discharge。15 条接口记录中包含独立水尺读数，提取器只使用指定的两个 reading type；六条配对记录的批准状态为 Approved，测量评级为 Fair。来源、原件授权性质与提取字段见 [样例来源](examples/logan/SOURCES.md)。
- **实际需求。** USACE CWMS Rating Editor 通过有效日期选择版本，提供 Shifts 和 Measurements 页。这里把版本与逐步复核留在离线账本；桌面编辑器的移位图形编辑和数据库维护仍由原系统完成。[CWMS 使用手册](https://www.hec.usace.army.mil/confluence/cwmsdocs/cwmsum/3.4/cwms-rating-editor/rating-editor-tabs)
- **表型参照。** USGS dataRetrieval 定义 base、corr、exsa，区分已移位表与仪器校正。本工具读取归档文件；站点检索及当前文件下载由数据提供方维护。[dataRetrieval 文档](https://doi-usgs.github.io/dataRetrieval/reference/readNWISrating.html)
- **复核参照。** USGS 修订流程要求结合测次、水位范围和记录背景判断重要性。这里导出有符号误差、来源、覆盖边界，正式评级和修订仍需专业人员结合完整站史决定。[USGS 修订指引](https://water.usgs.gov/osw/RevisionsGuidance.html)

项目使用 CLI、无图片或图形依赖。版本目标、验证结果和未覆盖问题见 [版本记录](VERSIONS.md)。
