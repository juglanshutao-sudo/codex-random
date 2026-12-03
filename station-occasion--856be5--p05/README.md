# Station Occasion · 红外相机检出历史整理器

让调查员把本地 Camtrap DP 部署和观测表整理成同站点、同时间窗的 **检出历史** 与 **有效相机日**。从任意矩阵单元可以查到原始观察编号、具体部署、可用时段与故障记录行号。只需 Python 3.10 或更高版本的标准库，可离线使用。

## 运行

在本项目目录执行。每次 build 写入一个新目录；修改 CSV 或设定后可分别保存两版并比较。

```sh
python3 -B station.py build examples/wetland results-01
python3 -B station.py explain results-01 reed 1
python3 -B station.py build examples/mica mica-results
python3 -B station.py build examples/camtrapr camtrapr-results
python3 -B station.py build examples/camtrapr-staggered staggered-results
python3 -B station.py explain staggered-results StationC 3
python3 -B -m unittest discover -s tests -v
```

湿地示例 reed 第一窗有两台相机，去除各自故障再合并后有效 22 小时，总设备工作 30 小时。观察 offline 属于故障中的设备 A；同一时间段设备 B 的 pair 才是这格判为 1 的阳性记录。下一天零点的 midnight 归第二窗。可直接重新打开随项目提供的结果。

```sh
python3 -B station.py explain evidence/wetland reed 1
```

## 带入自己的数据

复制一个样例目录，替换下列 UTF-8 CSV。保留原字段名，可另有其他 Camtrap DP 列。支持标准 1.0.2 的分析子集，兼容有、无 BOM 的文件。输入结构错误以文件和行号报告；未知部署等可复核的观察会进入异常清单。

| 文件 | 必需列或字段 | 含义 |
| --- | --- | --- |
| deployments.csv | deploymentID, locationID, deploymentStart, deploymentEnd | 每次部署一行，每个地点可有多台。可选 cameraID 用于检查同一台相机重复部署。可选 timestampIssues=true 会把该部署整段隔离。 |
| observations.csv | observationID, deploymentID, eventStart, eventEnd, observationLevel, observationType, scientificName | 观察 ID 唯一。可选 eventID 保留关联。以 eventStart 分窗，事件跨窗只登记一次，检测必须由同一有效部署覆盖整个事件。 |
| outages.csv（可省略） | deploymentID, start, end, reason | 故障时间必须包含在所属部署内；多条重叠记录可保留不同原因。 |
| settings.json | species, survey_start 或 station_starts, occasion_hours, occasions, partial, level | 复制示例改为目标物种、带时区的起点、正整数窗长（小时）和窗数。partial 选 any 或 full，level 选 event 或 media。 |

时间用带 T、秒及 Z 或 ±hh:mm 的 ISO 时间戳，可到微秒。UTC 偏移小时范围为 00–23、分钟为 00–59，支持半小时和四分之三小时偏移。全部转换为 UTC 进行计算，报告也采用 UTC。窗长按经过的小时数计算，因此跨夏令时后当地钟面起点可能改变。部署、调查窗口、故障均为左闭右开区间；事件结束时间是最后一个观察时刻，若恰好落在设备退出或故障开始时刻，则整行进入异常清单。部署最后一刻的媒体应按项目的取回时间定义复查。

共同起点用 survey_start。错峰调查可改用 station_starts 对象，逐一写入每个 locationID 及其带时区的起算时刻。两项择一，逐站配置须恰好覆盖部署表中的全部地点。同列 O1 表示各站从自身起点开始的第一窗，绝对时间可在 cells.jsonl 中查询。三站的完整示范见 [错峰设定](examples/camtrapr-staggered/settings.json)。该例按当地布设日零点分窗，相机从当日中午投入使用。

将调查起点或 partial 的变体保存在另一份 JSON，可经 `--settings variant.json` 传给 build。未标时区、未知策略、重复观察 ID、同一 cameraID 重叠部署或错误故障区间使本次导入停止。没有 cameraID 时按独立部署计设备时长。未提供故障表意味着按登记的部署时间连续有效；操作前应确认所选分类层和时间范围已完成调查数据整理。

## 解读输出

| 文件 | 使用方式 |
| --- | --- |
| history.csv | 行为地点，O1…为时窗。1 代表有效目标记录，0 代表有符合方案的调查努力且未检出，NA 代表无可用机会或按策略剔除。 |
| station_days.csv、device_days.csv | 前者将同地点有效时间段求并，后者累加各设备工作时长。单位 24 小时/日，矩阵轴与 history 相同。 |
| cells.jsonl | 每行一格，保存精确微秒、两种努力量、处理结果、部署/故障片段和观察行。用 explain 命令查询。 |
| observations-audit.csv、exceptions.csv | 每条原始观察的处理结果；异常子表列出未知部署、时钟故障、超出部署或与离线时段冲突的行。 |
| settings.json | 此次使用的设定，能用作下次 build 的 --settings。原始 CSV 由用户连同结果目录归档。 |

any 接受只要有正时长的窗。full 要求该站点在整个窗内至少一台可用相机，部分窗即使有阳性也输出 NA，同时在单元审计中保存阳性。两种策略均把零时长记作 NA。部署有观察行时，须至少一条所选层记录完整落在该设备正常运转期间，才将其视为具有所选层覆盖。其余正常时段标记 level_unavailable。故障、时钟问题和部署外的行优先写入异常清单，并保留原行号。已完成标注且确无观察的部署仍提供调查努力。动物学名采用大小写敏感精确匹配，不能用近似拼写匹配替代分类学确认。

本工具输出调查史和努力量；适用性依赖于人工对记录完整性、相机视域及物种辨识的判断。[参照、需求证据与样例出处](docs/references.md) · [预先手算的边界](docs/validation-plan.md) · [阶段记录](docs/iterations.md)

[独立评审与复验记录](reviews/README.md)
