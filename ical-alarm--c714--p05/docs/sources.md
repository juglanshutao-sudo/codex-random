# 需求与参照

查阅日期为 2026-12-01。目标用户是保留了迁移前后两份导出的日历维护者。

| 来源与实际查阅对象 | 能力、证据及与本项目的关系 |
| --- | --- |
| [Google Calendar Community 用户的复现报告，2023-01-19](https://support.google.com/calendar/thread/197942453/reminders-alarms-not-imported-when-importing-ics-file-to-calendar-other-than-default-one?hl=en) | 用户报告同一份 ICS 导入不同目标日历后，原先分别提前 1、3、24 小时的提醒在一个目标中被忽略。这是具体使用情形，不能推断所有当前版本行为或故障率。本项目对重新导出的提醒给出可核对的次数和时刻。 |
| [Nextcloud Calendar #777，用户迁移报告](https://github.com/nextcloud/calendar/issues/777) | 用户迁移后发现个别事件消失，并用下载的 ICS 与原件比对。说明按 UID 标识整项消失有实际场景。该案例也涉及循环事件，本工具对此标记排除。 |
| [RFC 5545 §3.3.5、§3.3.6、§3.6.6、§3.8.6.2–3](https://www.rfc-editor.org/rfc/rfc5545.html) | 查阅本地时间歧义、日期时长与精确时长、结束锚点、UTC 绝对触发和追加次数；用独立手算断言验证。直接实现时间规则，范围限于非循环 VEVENT。 |
| [Python icalendar 的 Alarms API](https://icalendar.readthedocs.io/en/stable/reference/api/icalendar.alarms.html) 与[固定版本的真实客户端测试文件](https://github.com/collective/icalendar/tree/b0b8f224725da10d4226cb8aba0aa261c4b6b891/src/icalendar/tests/calendars) | 查阅 AlarmTime 的触发与确认状态，读并运行了 Google Calendar、Etar、Thunderbird 三份公开导出。此工具比较两个文件的触发次数，未追踪客户端的 snooze/acknowledge。 |
| [Google Calendar API 的提醒模型](https://developers.google.com/workspace/calendar/api/concepts/reminders) | 查看日历级默认值、单事件覆盖和传递方式。由导出不能恢复未写入文件的账户默认配置。因此报告明确标记范围，且相同时间的不同动作独立计数。 |
| [Thunderbird 的导出与共享帮助](https://support.mozilla.org/en-US/kb/exporting-and-sharing-a-calendar) | 查看按日历导出并保存 ICS 的实际路径。迁移者可保留两份这样的文件。本文工具补充文件级语义比对，不连接用户账户。 |

第三方文档和用户帖子只作引用。公共样本按固定提交在线读取后自动从临时目录移除，仓库内只保存 SHA-256 和独立计算的触发时刻。上游项目使用 [BSD-2-Clause](https://github.com/collective/icalendar/blob/b0b8f224725da10d4226cb8aba0aa261c4b6b891/LICENSE.rst)。项目内的测试输入、两份演示导出和实现均为本项目新作。
