# Calendar Fold · 跨时区周班审阅器

同一张值班台在纽约与伦敦之间交接。纽约在 2024 年 11 月 3 日有两个 01:30。哪一个会撞上伦敦班？用当地周规则写一份 JSON，即可离线展开班表，看到两个候选 UTC、交叠的准确区间，并将已经选定的实例交给日历或电子表格。

## 直接体验

需要 Python 3.11+ 和 IANA 时区数据。Linux 通常由系统 tzdata 包提供，Windows 可在有网时为同一 Python 安装 tzdata 包。日常运行只读取本机数据。进入项目目录后执行以下命令。

```sh
python -B demo.py
python -B calendar_fold.py audit examples/autumn.json --fold late --issues-only
python -B calendar_fold.py audit examples/spring.json --gap skip --view-zone America/Chicago
python -B calendar_fold.py audit examples/lord-howe.json --view-zone Australia/Lord_Howe
```

秋季样例要求纽约每周日 01:30 值班 45 分钟，伦敦每周日 06:15 接班 30 分钟。10 月 27 日两班正好衔接。11 月 3 日按 early 策略，纽约 05:30Z 上班；按 late 策略是 06:30Z，和伦敦相撞 15 分钟。11 月 10 日无论使用哪种策略，两班都相撞 15 分钟。核对 [实测记录](evidence/demo.txt)。

## 审阅自己的班表

复制 [秋季周班样例](examples/autumn.json)。所有字段必填。此版审阅共同、排他资源的重复班次，每条规则只占用一个资源。

| 字段 | 用途 |
| --- | --- |
| id | 班表和各规则各有稳定 ID，可用小写英文字母、数字、短横线和下划线。条款修改时保留 ID。复制成另一份独立班表时更改班表 ID。 |
| from / through | 含首尾的日期范围，按各规则的当地**开始日期**筛选。支持 1970–2099 年间连续 1–732 天。区间外开始的班次不参与扫描。 |
| gap | skip 跳过本次并在审阅报告列明；shift 根据时区的实际跳变量向后顺延，比如 02:15 顺延成 02:45。 |
| fold | early 选择首次出现，late 选择第二次出现。报告保留两个候选 UTC。 |
| title / resource | 班次名称及资源名称。资源名称大小写敏感，相同资源的区间交集即冲突。 |
| zone / weekday / at | 本地 IANA 时区、ISO 星期（1=周一，7=周日）及 24 小时制 HH:MM。 |
| minutes | 1–10080 的实际经过分钟数。结束时刻在 UTC 上加时长后转换显示，支持跨午夜及跨换钟。 |

命令行的 --gap 和 --fold 在本次操作覆盖文件策略。审阅、导出和回读采用相同覆盖参数。多周时钟按当地公历推进；声明过跳过的缺口在报告中保留，导出仅写入确定的实例。首尾相接的两个班次可正常交接。改日期、资源或策略后重新运行即可。

## 导出和回读

```sh
python -B calendar_fold.py export examples/autumn.json shifts.ics --fold late
python -B calendar_fold.py verify examples/autumn.json shifts.ics --fold late
python -B calendar_fold.py export examples/autumn.json shifts.csv --fold late
python -B calendar_fold.py verify examples/autumn.json shifts.csv --fold late
```

export 原子替换目标文件。每个日历实例都有 UID、UTC 起止、原时区及决策，ICS 可导入支持 iCalendar 的客户端。单次 UTC 事件使接收方得到确定的班表范围。CSV 为 UTF-8，带表头和公式前缀保护。verify 接受本工具的交换格式，重算并按 UID 比对，能识别漏项、多项、重复和字段改动。返回值 0 表示成功，1 表示有效文件与计划不同，2 表示输入或文件结构错误。audit 即使发现冲突也返回 0。

## 复验与边界

```sh
python -B -m unittest discover -s tests -v
python -B evidence/probe.py
python -B demo.py
```

查看 [方案与来源](docs/design.md)、[阶段与验证记录](evidence/stages.md)、[CSV 实例](examples/autumn.csv)、[ICS 实例](examples/autumn.ics)。班表样例为本项目构造，时区来自 IANA 数据。政府更改规则或数据库版本不同时，将来时刻可能改变；已导出的 UTC 实例固定。计划只表达周重复、固定实际工时、单一资源和全计划歧义策略。排班者决定有意并行的资源和覆盖区间，软件不推断劳动合同、最低覆盖需求或第三方日历的优先级。

## 在交接前比较两种换钟策略

`python3 calendar_fold.py compare examples/autumn.json --fold late` 按同一个班次 UID 对齐两份结果，列出移动、新增或跳过的实例，再列出发生变化的资源冲突及精确 UTC 交集。示例中纽约值班后移一小时，与伦敦交接新增 15 分钟重叠；下一周相同的冲突会从差异报告中省略。历史时区存在秒级跳变，审阅输出会保留涉及秒的当地时刻和交叠长度。[示例差异](evidence/v3-policy.txt) · [修订记录](evidence/stages.md)
