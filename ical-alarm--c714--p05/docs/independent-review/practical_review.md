# P05 · 日历提醒迁移核对

独立审阅者为 /root/practical_review。冻结提交 `a22611eb5fd95aad64856a67b5bacd15ec22e0e9`。环境为 Linux x86_64、Python 3.12.14。审阅者未开发或修改该项目，功能试运行和变更样本均在审阅者的私有临时目录。

**结论：通过。** 两份 ICS 的配对、差异、未覆盖事件和退出码符合已声明的独立事件范围。

从项目根目录运行 `python -B alarm_audit.py examples/before.ics examples/after.ics --format json -o /tmp/c714-practical/P05/report.json`，重新打开 JSON，并用 `cmp` 与随附报告逐字节核对。4 个 UID 均发生变更，2 次提醒保留、5 次消失、1 次新增。执行 `python -B -m unittest discover -s tests -q`，13 项通过。

独立边界测试采用 2025 年纽约秋季换时。建立两份有效 VCALENDAR 2.0，事件 UID 为 FALL-SHIFT，DTSTART;TZID=America/New_York 为 20251102T090000，DISPLAY 提醒分别为 -P1D 和 -PT24H。在旧文件加入另一个 UID SERIES 的每日两次循环条目，在新文件将同 UID 改为普通条目。用相同 CLI 加 `--format json --check` 导出并重开。旧提醒为 11 月 1 日 13:00 UTC，新提醒为 14:00 UTC，排除一组 SERIES。退出 3 优先于差异退出码。审阅了 ics_input.py 中对整个 UID 的排除、alarm_time.py 的民用日历日和绝对秒换算，以及 alarm_audit.py 的多重集合比较。

实际联网运行 `python -B tests/check_public_exports.py`，从 collective/icalendar 固定提交 b0b8f22 下载 Google、Etar 和 Thunderbird 的公开 ICS，分别成功回读 4、3、2 条预期 UTC/ACTION 断言；哈希分别以 6143bdfe、f1c29ac9、59f10052 开头。项目提供上游许可、需求报告和 RFC 5545 对照，内置双日历是自制演示。没有连接实际用户账户或观测真实通知送达。
