# 提醒清单 · iCalendar Alarm Audit

从原日历和迁移后的日历各导出一份 ICS。提醒清单按事件 UID 对齐两份导出，把每个独立事件的 VALARM 展开为实际计划触发的 UTC 时刻，列出保留、消失与新增的提醒。适合在停用旧日历前核查事件移时、多个提醒遗漏、触发方式改变或重复次数缩减。

## 运行

需要 Python 3.11+ 和系统 IANA 时区数据。演示和日常审计均可离线运行。在此目录执行：

```sh
python3 alarm_audit.py examples/before.ics examples/after.ics
python3 alarm_audit.py examples/before.ics examples/after.ics --format json -o my-report.json
python3 -m json.tool my-report.json
python3 -m unittest discover -s tests -v
```

该样例含跨春季换时的提前一天提醒、相对结束的重复提醒、同刻重复提醒和增删事件。两份导出有 4 个不同 UID，共保留 2 次、失去 5 次、新增 1 次提醒。纽约 3 月 9 日上午 9 点的事件，把提前一天改成提前 24 小时，会让提醒比原来提前一小时。完整输出见 [示例报告](examples/report.json)。

真实文件用法：

```sh
python3 alarm_audit.py old.ics new.ics --before-zone Europe/Berlin --after-zone Europe/Berlin --check
```

对于浮动时间和全天 DATE，两侧可分别指定迁移前后用户的当地时区。缺少所需时区时，报告会列出被跳过的 UID；同一 UID 另一侧也退出比较，避免误报丢失。脚本按用户输入的文件路径读写，不会连接日历账户。报告覆盖同名输出时先写临时文件，拒绝把输入日历用作报告路径。

## 如何判读

- UID 是两侧唯一配对依据。UID 改写会出现一条移除和一条新增记录。同一 UID、UTC 时刻、ACTION 的次数按多重集合比较，因此同刻重复可以部分保留。改变触发时刻或动作表现为一条失去与一条新增，程序不会猜测两个无标识提醒的配对。
- 每侧显示 DTSTART 及来自 DTEND 或 DURATION 的明确结束时刻。开始与结束均相同但有提醒差异，优先核查提醒定义。没有提醒的事件增删、时刻或状态变化也会列出。已取消事件不计入计划触发。
- 支持起始/结束相对触发、绝对 UTC 触发、REPEAT/DURATION、一天和 24 小时跨 DST 的不同语义。每个事件最多展开 100,000 次提醒。文本和 JSON 的时刻均为 UTC。
- 仅比较单一 VCALENDAR 2.0 内的非循环 VEVENT。整组排除 RRULE/RDATE/EXDATE/EXRULE和例外实例。优先使用文件自己的 VTIMEZONE；无嵌入定义的 IANA TZID 使用安装的时区库。VTODO 和其他组件不进入比较。损坏的结构、重复非循环 UID、缺失的关键属性、中断的重复定义或未知外部 TZID 产生诊断。解析器关注影响时刻与动作的字段，无法用于验证完整 RFC 合规性。
- 内嵌时区支持固定观测、DTSTART、逐日 RDATE 列表和常见 YEARLY 转换规则。支持指定月份的序数星期或月日，可带 INTERVAL 和 UNTIL。更复杂的规则会以具体原因排除整个 UID。时区内的 RRULE 与事件本身的循环规则独立。秋季重复本地时间和春季缺失本地时间依 RFC 5545 选择相应偏移。
- 结果反映导出中的提醒定义。系统通知权限、已经暂停或确认的提醒、实际收取、账户日历的默认提醒、邮件收件人以及描述内容均在审计范围之外。
- 默认成功写出报告后返回 0。添加 `--check` 时，0 为全部覆盖且相同，1 为全部覆盖且有差异，3 为有 UID 被排除，优先于差异。输入或写入错误返回 2。

## 证据

[需求与参照](docs/sources.md) · [迭代记录](docs/iterations.md) · [真实导出比对](docs/public-exports-v3.txt)。可选命令 `python3 tests/check_public_exports.py` 联网取回固定提交的公开测试导出，核查命令行与重开的 JSON。自制示例采用虚构事件。源码、文档与自制样例按 [MIT](LICENSE) 授权。

[独立审查、反例与复验记录](docs/independent-review/README.md)
