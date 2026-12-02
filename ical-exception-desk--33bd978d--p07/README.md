# 日历例外对账

日历迁移人员可以用两份 `.ics` 回答一个具体问题：**导入以后，哪一次会议被移时、恢复或撤销了？** 输入迁移前导出、迁移后重新导出，再选复核时区和日期。工具逐个比较原排期与实际起止，输出文本或可保存的 JSON。两份日历都只读，本地运行无需账户。

## 五分钟演练

在本项目目录中使用 Python 3.11 或更新版本。实测 Python 3.12.14、`icalendar` 6.3.2 与 `python-dateutil` 2.9.0.post0；需要可用的 IANA 时区数据库。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python desk.py examples/before.ics examples/after.ics --from-date 2026-03-01 --until 2026-04-12 --zone America/New_York
```

场景是纽约修复工作室的周一晨会。源日历把一次晨会移到周二，取消另一次，并排除三月底的一次；目的日历把周二会议再推迟，同时丢失了两条停会记录。这对文件是为复核编写的演练数据。两端还保留一场两天的闭馆盘点，可用 `--all` 检查它的日期和排期。

| 原排期（纽约） | 变动 | 迁移前 | 迁移后 |
|---|---|---|---|
| 3 月 9 日 09:00 | `retimed` | 3 月 10 日 11:00–11:45 | 3 月 10 日 11:30–12:30 |
| 3 月 16 日 09:00 | `restored` | 单次取消 | 周一 09:00–09:45 |
| 3 月 30 日 09:00 | `restored` | 主事件的 EXDATE 排除 | 周一 09:00–09:45 |

文件将 3 月 9 日的原始身份从纽约本地时间改写成 UTC。两者都指向 `2026-03-09T13:00:00Z`，所以报告只生成一条移时记录。将 CLI 输出保存，重开 JSON，并与金标核对：

```sh
python desk.py examples/before.ics examples/after.ics --from-date 2026-03-01 --until 2026-04-12 --zone America/New_York --json > migration.json
python -m json.tool migration.json
cmp migration.json evidence/migration.json
python -B -m unittest -v
```

## 在自己的日历上复核

1. 从来源日历导出 ICS。完成迁移后从目的日历重新导出同一排期。用这两个路径替换演练命令中的文件名。
2. `--from-date` 包含当天，`--until` 排除当天，日期按 `--zone` 解释。原始开始落入窗口、实际开始落入窗口，或会议从窗口前持续到窗口内，都纳入检查。若任一侧命中，回查另一侧同一身份，可能显示窗口外的实际时间。
3. 按 `uid` 和 `original` 找到系列与原定实例。`before`、`after` 给出实际 `start`、`end`、标题、状态和来源。带时刻的值统一输出 UTC，全天日期按原日期输出，结束日期为排他边界。取消或排除行中的时间是被撤销的时段。
4. `restored`、`withdrawn` 分别表示由停用转为排期、由排期转为停用；`status` 表示两种停用原因互换。`added`、`removed` 表示另一端找不到身份；改时为 `retimed`，仅改标题为 `renamed`。同时发生多项更改时优先报告状态，再报告时段，再报告标题，两端字段仍可逐项比较。`--all` 追加 `unchanged`。退出码 0 表示成功生成报告，可有差异；输入或用法错误退出 2，诊断写往标准错误。

## 核对机制与适用范围

- 同一 `UID` 应有一个系列主事件。按 DTSTART、RRULE 与 RDATE 生成原始时点，以 EXDATE 标记排除，再应用独立 VEVENT 的 `RECURRENCE-ID`、实际时段和 `STATUS:CANCELLED`。重复来源产生的相同身份合并；显式例外优先。同一次会议即使改到下个月，原始键仍可追踪。
- 相同绝对时刻的时区表示可以配对。全天身份保留日期；浮动时间采用 `--zone`。纽约春季跳时中不存在的规则实例会跳过且不消耗 `COUNT`。按 `DTEND` 定义的定时会议沿用主事件的实际经过时长；`DURATION` 中周和日按日历推进，随后在时间线上加时、分、秒。
- `RDATE` 支持日期与日期时间。`RDATE;VALUE=PERIOD`、`RANGE=THISANDFUTURE`、旧式 `EXRULE`、无主事件、重复主事件或重复例外会给出错误。每条 RRULE 从 DTSTART 起至所需边界最多检查 250,000 个实际枚举的候选；例如，将多年以前开始的秒级系列展开到今天，可能需要先在原应用拆分系列。
- 对账范围是身份、排期状态、起止和标题。出席人、重复闹钟、地点与会议链接不参与差异计算。若导入器重写 UID 或原始实例时刻，工具会显示增删；单次普通事件更改 DTSTART 也会改变这里使用的原始键。时区规则采用解析器与本机数据库，使用同名但不同定义的非标准 VTIMEZONE 的两个导出需先分别规范化为 IANA 时间或 UTC。

## 需求与参照

2026-12-01 查阅 Google Calendar 帮助的实际迁移流程：用户从来源账户导出 `.ics` 后在目的账户导入，导入副本与来源不会持续同步。该工作流证明可获得两份供复核的快照。逐实例核对能减少人工翻查的推断，通过上述三处已知差异验证；本项目没有访谈计时数据。[Google Calendar 导入帮助](https://support.google.com/calendar/answer/37118?hl=en)

| 实际查阅或运行的参照 | 借鉴、验收及保留的差距 |
|---|---|
| [RFC 5545 §3.8.4.4](https://datatracker.ietf.org/doc/html/rfc5545#section-3.8.4.4)、[§3.3.6](https://datatracker.ietf.org/doc/html/rfc5545#section-3.3.6)、[§3.8.5.3](https://datatracker.ietf.org/doc/html/rfc5545#section-3.8.5.3) | 读原始实例键、日历时长及递推规则。测试用独立 UTC 金标区分原排期与实际开始，亦区分 DST 前后的 24 小时和一天。只实现上述复核范围。 |
| [Google Calendar recurring events](https://developers.google.com/workspace/calendar/api/guides/recurringevents) | 查阅实例字段和单次取消示例。Google 的 `originalStartTime` 与实际 `start` 可以不同。演练以相同思路关联两份离线 ICS，无需调用其账户 API。 |
| [dateutil.rrule 文档](https://dateutil.readthedocs.io/en/stable/rrule.html) | 查阅无效日期和不存在本地时刻的计数语义，实际运行跨跳时的三次日规则。代码以存在性检查和有效计数处理这个边界。外部规则引擎仍决定其余高级 RRULE 组合。 |
| [icalendar 的 Google 导出测试样本](https://github.com/collective/icalendar/blob/b0b8f224725da10d4226cb8aba0aa261c4b6b891/src/icalendar/tests/calendars/alarm_google_future.ics) | 下载固定版本，去除个人日历名和邮件提醒后实跑。2024-10-04 18:15–19:00 UTC 的事件带三条显示提醒，只生成一个实例。它验证真实文件结构；迁移故障由另外两份可控样本覆盖。 |

## 代码、样本与审查

`desk.py` 是 CLI 和比较引擎，`test_desk.py`、`test_calendar_edges.py` 是端到端演练与回归用例。[阶段证据](evidence/stages.md)、[迁移金标](evidence/migration.json) 与[独立复验](reviews/P07-p08.md)记录失败输入和更正结果。负责人为 P07，批次协调者参与实现解析、展开与边界回查。工具使用 Python、zoneinfo、icalendar、dateutil 和本地命令行。

演练数据为本项目编写。实物样本保留 `PRODID` 和 event UID，去除了上游的 `X-WR-CALNAME` 及一条邮件提醒。修改后 SHA-256 为 `6cd50b75329ce39f321c416328acd26ebca706a7c8a5c4903b1f96ee44f54d0d`。上游 Plone Foundation 的 BSD 2-Clause 版权声明随样本保留。[上游版本](https://github.com/collective/icalendar/tree/b0b8f224725da10d4226cb8aba0aa261c4b6b891) · [样本许可证](examples/ICALENDAR-LICENSE.txt)
