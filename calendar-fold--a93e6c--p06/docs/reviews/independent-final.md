# P06 Calendar Fold 独立终审

任务 20261201-a93e6c-P06，原评审 /root/review_tools，2026-12-01 UTC。以 git archive 8eee21612d80bb1057ba4fe1d1b66f6faa219474:calendar-fold--a93e6c--p06 作独立项目导出。Linux x86_64 / Python 3.12.14。复查 exchange.py 的 CSV 解码、calendar_fold.py 的秒级显示及 compare。逐命令输出与现场生成的输入见同名 txt。

**建议在声明范围内通过。** 初审记录的两项问题均已关闭。

- 用标题 =1+1 重新导出 CSV，删除保护用单引号；旧 verify 误报全部一致，新 verify 返回 2 并准确指出 CSV 第 2 行转义不符合格式。原样 CSV 与 ICS 都能回读。
- 用 1972-01-07 的真实 Monrovia / UTC 两条规则重现初审的 30 秒交叠。系统 zdump 确认切换时刻，audit 现在显示 gap +44m30s、实际开始 00:44:30 和 00:45:00Z–00:45:30Z (30s)。

**V3 策略影响。** compare 将 Monrovia 从 shift 改为 skip，独立验证结果为一个实例消失及一项 30s 冲突消失。纽约换钟样例中，从 early 改 late 恰好移动一个实例，新增 06:30Z–06:45Z 的一项冲突，次周已有冲突未进入差异；原样策略返回零变化。两个方向与手算半开区间一致。

**兼容性。** 重新导出秋季六个事件，独立 icalendar 6.3.2 及标准 CSV 阅读器逐 UID 核对起止。dateutil 的折叠候选与程序一致。用相反 fold 验证已导出文件返回 1，无效时区返回 2，项目 11 项测试通过。结论限于本机时区数据库及本工具展开的周规则与交换格式。
