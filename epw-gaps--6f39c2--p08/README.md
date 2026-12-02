# EPW Gaps · 建筑气象缺测定位

在将天气文件交给建筑能耗模型前，按月检查温度、辐射和风等十个变量，定位需要回查供应方的小时和物理行号。运行环境为 Python 3.9+ 标准库，离线可用。

```sh
python3 epw_gaps.py examples/month-seam.epw --fields dry_bulb,global_horizontal,wind_speed
python3 epw_gaps.py examples/month-seam.epw --months 2 --fields dry_bulb --format json -o audit.json
python3 epw_gaps.py examples/month-seam.epw --fields dry_bulb,global_horizontal,wind_speed --format repair-csv -o repairs.csv
python3 -B -m unittest discover -v
```

可直接打开 [两天完整示例](examples/month-seam.epw) 和 [实际报告](examples/audit.txt)。例中 1 月 31 日 H23 至 2 月 1 日 H01 连续 3 小时的气温缺测，原文件第 31–33 行。下一小时整行缺席，报告指向两侧第 33、34 行。H04 出现两次，第 35、36 行都应复查，JSON 保留两行各字段原值和来源年。2 月气温的 24 个计划小时中，21 个可用，覆盖率 87.5%。

## 怎么读

- 按 `DATA PERIODS` 首尾日期（两端均含）及第 5 行闰日标志建立一轮本地标准时时轴，支持跨元旦。H01 表示当日第一个小时，H24 为末小时，均使用 EPW 原标签。原行可按时间乱序，另列物理顺序倒退的位置。字段报告按 EPW 时序生成，每个区间的两端分别给原行号。
- `absent` 为整条记录空缺，前后行号按时间轴邻居定位。文件首尾无邻居时返回空列表。`duplicate` 为同一小时存在多条记录，计作一个有歧义的小时。二者在结构报告各列一次，并进入每个变量的覆盖分母。
- 唯一记录中，`sentinel` 表示值达到该字段缺测阈值，`blank` 为空白，`invalid` 为非数字、非有限或超出字典范围，`ok` 为通过这些检查的值。覆盖率为 100 × ok / 该月在声明时段内的小时数，四舍五入至三位。有效夜间零辐射、静风均计入 ok。该指标只度量原文件可用性，无法识别已经填补过的数字。
- 选项接受逗号分隔列表，筛选后的区间在月份边缘截断。默认报告列出全部变量。文件物理顺序诊断作用于整份文件。运行成功（包括发现缺口）返回 0，格式、参数或读写错误返回 2；`-o` 成功后原子替换目标，拒绝覆盖输入。

| 变量 | EPW 列（从 1 起） | 有效范围 | 缺测阈值（含） |
| --- | ---: | --- | ---: |
| dry_bulb / dew_point | 7 / 8 | −70 < °C < 70 | 99.9 |
| humidity | 9 | 0–110 % | 999 |
| pressure | 10 | 31000 < Pa < 120000 | 999999 |
| infrared / global_horizontal / direct_normal / diffuse_horizontal | 13 / 14 / 15 / 16 | ≥ 0 Wh/m² | 9999 |
| wind_direction / wind_speed | 21 / 22 | 0–360° / 0–40 m/s | 999 |

支持八行表头、35 列数据、单期、逐小时、M/D 起讫日期，最多一轮气象年。闰日以头部声明为准。接受 UTF-8（含 BOM）和 Latin-1，逐物理行读取 CSV。分钟接受 60 和真实 TMY3 文件使用的 0。多段、亚小时、带年份的多年度时段及未支持的日期写法均给出诊断。其他 25 列与全部地理字段未做内容质检。结构正常的空时段按声明日期全列缺席。

## 给供应方的逐小时修复表

`--format repair-csv` 输出每个受影响时槽的一行。先把连续且“变量与原因”完全相同的小时并为窗口，再按 **窗口小时数 × 受影响变量数** 降序排列，同分时先列靠前的时段。假设每个选定变量权重相同；选择更少变量或月份会重新计算排序。此分数衡量原始可用数据量，无法推断对具体建筑的能耗影响。

`window_rank` 和 `window_affected_field_hours` 在同一窗口各行重复，让表格可逐行筛选。一个三小时三变量窗口影响九个字段小时。干净文件仅输出表头。每个受影响时槽的 `source_rows_json` 包含全部对应物理行号、来源年和原始单元格文本；`reasons_json` 逐变量记录诊断。整行缺席时给出时间轴前后最近的物理行号，边界缺邻居时留空。该表采用 UTF-8 与 CSV 双引号转义，可在电子表格内按 rank、slot 或 affected_fields 筛选。[两日实际修复表](examples/repairs.csv)

## 真实天气文件复核

Phoenix Sky Harbor TMY3 的 8,760 个时槽按月取自 10 个不同年份。独立逐日枚举确认时序完全覆盖；十个目标变量均通过此次检查。文件有 4,154 个全球水平辐射为零的小时。逐月分母、日历和原值均用本地真实样本核查。[复核结果](evidence/phoenix.json) · [EnergyPlus 固定版源文件](https://raw.githubusercontent.com/NatLabRockies/EnergyPlus/b10606f1eca4a281ea92fb60980b9b3d2f697036/weather/USA_AZ_Phoenix-Sky.Harbor.Intl.AP.722780_TMY3.epw)

```sh
curl -fL https://raw.githubusercontent.com/NatLabRockies/EnergyPlus/b10606f1eca4a281ea92fb60980b9b3d2f697036/weather/USA_AZ_Phoenix-Sky.Harbor.Intl.AP.722780_TMY3.epw -o /tmp/phoenix.epw
python3 -B evidence/phoenix_check.py /tmp/phoenix.epw
```

在同一个年度文件分别以 17、31、73 三个种子选择故障位置。每次删除 4 小时并重复另外 4 小时，在三个连续小时埋入气温和全球水平辐射的阈值故障，另做一次空单元格和一次负风速。三变量合计每次 32 个已知异常字段小时。行数核查每次均显示 8,760 行，逐字段扫描缺测阈值每次定位 6 个；修复表三次都精确定位 32 个，额外标记 0 个。连续窗口分数均为 12、12、6、1、1。这个受控试验检验定位能力，不能估计真实站点缺测发生率。复跑 `python3 -B evidence/damage_study.py /tmp/phoenix.epw`。[独立注入、原行复核与基线](evidence/damage_study.py) · [逐种子原始输出](evidence/damage.json)

## 需求、参照与来源

2026-12-02 查阅以下原文。Weather Converter 文档的实际 audit 文件示例报告缺行、某字段有 8,760 个缺值，以及每月不同的原始年份。交给供应方核查时，还需要定位原 EPW 的哪些行、月份和变量影响可用率。[EnergyPlus 26.2 Weather Converter 与 audit](https://energyplus.readthedocs.io/en/v26.2.0/auxiliary-programs/auxiliary-programs.html#weather-converter-program)

| 参照 | 已有能力 | 项目补足的步骤 |
| --- | --- | --- |
| EnergyPlus Weather Converter | 转换天气、汇总缺值、范围和年份 | 保留输入，输出逐月分母及缺口前后行号 |
| EPW 数据字典 | 规定时间坐标、阈值及范围 | 把声明时段与每个物理行关联，验算连续区间。[字段字典](https://bigladdersoftware.com/epx/docs/9-4/auxiliary-programs/energyplus-weather-file-epw-data-dictionary.html) |
| Ladybug Import EPW | 输出各个气象变量的数据集合，列出缺测标记 | 汇总成可回查的整行缺失、字段缺失和重复槽报告。[组件说明](https://docs.ladybug.tools/ladybug-primer/components/0_import/import_epw) |

程序、测试、手工 EPW 和报告为本项目原创。Phoenix 仅从固定上游版本读取核验，本目录保存其摘要和 SHA-256，上游标头标注 NREL TMY Data Set (2008)。文档用于核对事实，未复制其表格、图片或第三方程序。版本实验见 [ITERATIONS.md](ITERATIONS.md)。
