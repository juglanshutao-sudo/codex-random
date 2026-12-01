# P06 · Calendar Fold 独立工程评审

任务 20261201-a93e6c-P06，评审人 /root/review_tools，2026-12-01 UTC。用 git archive fca10fdc1bc149007c1e971430f53ad2fe655aca:calendar-fold--a93e6c--p06 导至独立空目录。Linux x86_64、Python 3.12.14，独立日历阅读器 icalendar 6.3.2。检视 README、docs/design.md、roster.py、calendar_fold.py、exchange.py、实例及测试。

**判断**　真实时区过渡、半开区间碰撞、稳定事件 ID、展开和交换能串通；CSV 保护变动的漏检和现实秒级过渡的审阅显示应修复。

- **参照和实际规则。** 与 PEP 495 的两个时刻相符，分别用 dateutil 得到纽约 2024-11-03 01:30 的 05:30Z / 06:30Z。对 timeanddate 的指定日期换算、本项目逐周展开可解释美英不同切换日。PagerDuty 有层级覆盖，本项目将同一资源的交集显示出来交给排班人。此处验证的输入为构造班表和已发生的真实时区变化，未取企业真实人员信息。[PEP 495](https://peps.python.org/pep-0495/)
- **完整工作流。** 执行 audit autumn --fold early / late、spring --gap shift、lord-howe，真实半小时跳变处理正常。秋季碰撞由一次增至两次，各 15 分钟；10/27 紧接无重叠。export CSV/ICS，再 verify；另用 Python csv 和第三方 icalendar.Calendar.from_ical 重开，逐 UID 比较六个 UTC 起止，完全一致。把 late 文件按 early 校验，定位四项字段差，退出 1。无效 IANA 标识定位到规则 1，退出 2。原有 8 项测试通过。
- **中等问题，CSV 回读。** 输入合法标题 =1+1，导出 CSV 单元格带单引号前缀。删掉单引号，重新 verify，仍报告六项完全一致并退出 0。此时 CSV 中的单元格已是公式前缀；read_csv 对所有字段一律移去一个首引号，两个不同的磁盘值映射成同一内部值。需要校验转义形式，回归包括有意以单引号开头的标题、未经保护的公式以及普通文本。
- **中等问题，历史过渡的时间精度。** 独立命令 zdump -i -c 1972,1973 Africa/Monrovia 核到 1972-01-07 从 -00:44:30 改为 UTC。在该日给 Monrovia 00:00 和 UTC 00:45 各排 1 分钟并设 shift；运行 audit，实际交集 00:45:00Z–00:45:30Z。打印为“(0m)”，并将实际 00:44:30 的开始显示为 00:44。calendar_fold.py 第 54–62 行截断秒。区间模型正确，用户看到的分钟数失真。此日属于 README 承诺的日期区间。

逐命令原始输出包含秋季两策略、两个独立日历读数、CSV 修改行、Monrovia 新计划、zdump 结果及全部退出码。
