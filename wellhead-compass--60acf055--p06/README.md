# 井旁气压补偿 · Wellhead Compass

把潜入水中的非通气式绝对压力记录与井旁气压计的独立记录配对，算出每个水压采样时刻的**传感器上方水柱高度（米）**。输出保留原始水压行序、参与配对的两侧气压记录号，以及无法补偿的具体原因。适合外业回收仪器后核对 CSV 和交接计算依据。

## 第一次运行

在本项目目录下执行。Python 3.9+ 标准库，无需安装依赖。开发验证环境为 Linux 和 Python 3.12.14。输出目录名称须尚未使用，其父目录须存在。

```sh
python3 -B wellhead.py examples/site.json --out run-a
python3 -B wellhead.py examples/usu/site.json --out run-usu
python3 -B wellhead.py examples/site.json --verify run-a
python3 -B -m unittest discover -s tests -v
```

第一组为**合成外业交接案例**。13 条水压中算出 5 条，8 条带缺测原因。打开 `run-a/heads.csv` 查看第二条。它对应 UTC 01:05，取气压表第 2 条和第 1、3 条（同值重复），权重 0.5。气压由 99800 和 99400 Pa 内插为 99600 Pa。水压 111858.3125 Pa，水柱 1.25 m。第七条在一小时断档中，区间超出配置的 600 秒，水柱留空。[运行记录](evidence/cli.txt) · [结果 CSV](evidence/demo/heads.csv)

第二组为**公开教学算例**。Utah State 手册第 1 页给出潜水仪表 101.325 kPa、气压水柱 9.12515 m、换算系数 0.102 m/kPa 和答案 1.21 m。输入气压按该页数字反算为 89.46225490196079 kPa。两行共用的时间戳是人为指定的配对键。采用本工具的标准重力，结果为 约 1.209663351 m，与手册答案相差 0.337 mm，按手册小数位数均为 1.21 m。示例只使用这些数值，未复制手册、插图或真实观测记录。[教学手册](https://groundwater.usu.edu/assets/pdf/How_to_Levelogger.pdf) · [运行结果](evidence/usu/heads.csv)

## 使用自己的两份记录

1. 保留原始仪器导出和部署记录。确认水下列为未经补偿的绝对压力，空气列为同一部署点、相当高度处的现场绝对气压。已通气、水柱或水位高程、海平面修正气压、未知零点、厂商预置偏移都需要先查明基准。配置中的声明由操作者依据仪器元数据填写；工具无法从数值识别填错的声明。
2. 复制并编辑 [配置](examples/site.json)。`file` 相对于配置位置，指定两个独立文件。分别填写 `time_column`、`pressure_column`、`unit`、`site`。两份部署标签必须一致。水和气的 `reference` 分别为 `submerged_absolute` 和 `station_absolute`。单位可选 Pa、hPa、mbar、kPa、bar、psi，区分大小写。输入使用 UTF-8（兼容 BOM）、逗号、唯一列名、点号小数；可附其他列。
3. 时间写成 `2026-09-01T09:00:00+08:00` 或 `2026-09-01T01:00:00Z`。支持最多六位小数秒。需有明确 UTC 偏移，先从仪器时钟记录确认时区和夏令时。程序按偏移归一 UTC，无法据此校准一台真正走慢的时钟。
4. 设定 `density_kg_m3`（正有限数）以及 `max_gap_s`（非负数）。后者衡量两侧气压记录间的**整个跨度**，含上限，0 表示只接受同刻观测。设定应结合部署计划、天气变化及可接受的插值误差。
5. 运行命令，先核对 `summary.json` 的总数、质量标志和来源 SHA-256，再处理空值和负水柱。修正时另存输入副本，改用新输出目录。同一输入可用相同命令在新目录生成逐字节一致的四份文件。

## 补偿规则与交接文件

每份记录先独立换算为 Pa。气压时间去重、排序。水压逐行查找同刻气压，或查找最近的一左一右。两侧合法时，令 `w=(t−t₀)/(t₁−t₀)`，气压为 `p₀ + w(p₁−p₀)`。由 `(p水−p气)/(ρ×9.80665)` 得水柱。零压差保留零，有效负差保留符号并加 `negative_head` 标志。负值值得回查传感器是否出水、零点或大气压源。

| 文件 | 核对方法 |
| --- | --- |
| `heads.csv` | 每条水压记录一行。查看原时间、原始数值、UTC、`water_pa`、`left/right_records`、两侧 UTC 和 Pa、`span_s`、`right_weight`、所用 `air_pa`、`differential_pa`、`head_m`。 |
| `barometer.csv` | 每条原气压记录一行，含原始字段、换算值、UTC、同刻组的状态和记录号。两份 CSV 的记录号均从表头后第一个数据记录算 1，竖线连接多个编号。 |
| `coverage.csv` | 查看气压记录两两之间的开区间，以及首条前、末条后的时段。每段列出两端记录、能否内插、落入其中的有时标水压行数和首末水压时间。同刻观测的结果直接在 heads.csv 核对。 |
| `summary.json` | 水压总数、成功数、缺测数、气压总数、按原因及标志计数、配置、固定重力、软件版本、三份输入文件的 SHA-256。保留配置和两份对应原文件供复算。 |

交接时可用 `--verify` 和原配置重开已存目录。程序在临时目录独立重跑当前版本，核对三份原始输入哈希及四份交付文件的逐字节内容。输入有变化时显示来源角色，结果有变化时显示具体文件名，退出码为 2。复算需要原始输入及相同版本，此检查用于发现差异。

在示例气压覆盖表中，02:00–03:00 的跨度 3600 秒，超过允许的 600 秒，包含两条有时标水压。其一同时有水压读数错误。01:20–01:30 即使没有水压落入，也能看到气压端点异常。由此可以分别检查水压行的实际处理和气压记录仪本身的时间覆盖。[覆盖账](evidence/demo/coverage.csv)

十进制压力、单位倍率和微秒权重按有理数运算，输出阶段才把非整数转成十进制，默认显示最多 28 位有效数字。同刻且同值的记录共享数值，水压输出仍逐条保留。同刻组内有非法值时整组记 `invalid_pressure`，有不同合法数值则记 `conflict`。有合法时间的坏气压构成障碍，两侧区间都无法跨过它。无合法时间的气压保留在气压账中，因无法定位不参与查找。

| 水压行状态 | 含义与核对位置 |
| --- | --- |
| `exact` / `interpolated` | 已计算。同刻配对的左右记录相同，跨度与右权重均为 0。 |
| `water_invalid_time` / `water_invalid_pressure` / `water_conflict` | 先核对水压源时间、数值及同刻组。正且有限的绝对压力方可计算。 |
| `no_air_times` / `outside_coverage` | 无可定位的气压时刻，或测点位于气压序列之外。可用的单侧记录供追查。 |
| `air_invalid_pressure` / `air_conflict` | 当前所需气压端点含非法压力或重复冲突，可由左右记录号追溯。 |
| `gap_too_wide` | 两端有效、时间跨度超过限制。 |
| `head_out_of_range` | 水柱超出浮点数表示范围，检查配置量级。 |

`flags` 可含 `air_duplicate`、`water_duplicate`、`negative_head`。缺测行的 `head_m` 留空。单行质量问题正常导出并计数，进程返回 0；基准、文件、列映射、CSV 结构或输出路径错误返回 2。表头齐全的空序列会生成零条记录或相应缺测原因。输入和时间索引占用内存，适用于能完整读入本机内存的部署记录。

## 依据与适用范围

- Solinst 手册要求检查气压覆盖时间、站点位置和气压归一化。我们的配置要求同一部署点及现场原始绝对压，短区间才做线性内插，每行保留端点。远站海拔差和海平面气压换算需要独立资料。[Solinst §8.2](https://www.solinst.com/products/dataloggers-and-telemetry/3001-levelogger-series/operating-instructions/user-guide/8-data-compensation/8-2-manual-barometric-compensation.php)
- Utah State 把气压补偿、人工量深、井口测绘分成不同步骤。手册给出可用 Excel 重算的水柱算例，本项目把第一步做成可复算 CLI。要获得井口以下深度，另需人工量深或可靠的传感器安装深度。[Utah State 操作手册](https://groundwater.usu.edu/assets/pdf/How_to_Levelogger.pdf)
- Utah Geological Survey 的单井流程支持特定厂商的仪器文件、对齐、手动水位、漂移与高程校正。其文档提醒某些通用 CSV 会导入失败。这里提供任意列名映射，保留水下仪器的原采样时刻，拒绝推断漂移或静水面高程。[LoggerLoader 单井流程](https://github.com/utah-geological-survey/loggerloader/wiki/Single-Well-Process)

精度还取决于水密度、液柱静水平衡、井内空气与现场气压的代表性、时钟同步和标定。线性内插无法恢复两次气压观测间未记录的瞬变。现场操作依据和公开算例由上述文档提供，当前验收没有实际仪器校准数据或独立地面真值。

V0 探针、V1 工作流、V2 独立审查修正与 V3 交接验证见 [迭代记录](iterations.md)。本目录的 Python、测试、合成样例及文档为本次项目编写；外部资料保留原作者权利，只作指引与数值引用。项目负责人为批次 20261201-60acf055 的 P06（/root/p06）。本地开发工具为 Python 标准库、Shell 与公开资料检索。
