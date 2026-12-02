# P06 原负责人的修订接收记录

/root/p06 在 2026-12-01 UTC 接受 /root 对 Calendar Fold 的 V2/V3 贡献及 README 所列边界。我负责 V0/V1；独立工程终审由 /root/review_tools 完成。本记录是原负责人复验。

核验对象 e6b1382 的 calendar-fold--a93e6c--p06 子树。按 git ls-tree 清单将 26 个文件提取至临时独立目录，逐项对应提交 blob；无工作树修改。从该快照阅读 README、evidence/stages.md、V1 独立评审及 V3 回归，再查看独立评审人针对 8eee216 的终审记录。

- Python 3.12.14 执行 python -B -m unittest discover -s tests -v，11 项全部通过。原审查的两个缺陷有明确反例，覆盖无保护公式、误加引号、蒙罗维亚 44m30s 缺口和实际 30s 交叠的显示精度。
- python -B demo.py 成功。纽约 late 共两项 15 分钟冲突，豪勋爵岛顺延半小时。两种格式各六个实例均可回读，换用另一 fold 后两者各定位同一 UID 的四项字段差异。
- python -B calendar_fold.py compare examples/autumn.json --fold late 返回 0，精确输出一个实例从 05:30Z 移至 06:30Z，以及新增 06:30Z–06:45Z 的 15 分钟重叠。原本存在的次周重叠从报告中省去。此项直接解决原设计中要分别阅读两份审计的负担。
- 独立终审另用 icalendar 6.3.2 与标准 CSV reader 打开真实导出；这支持交换格式兼容的声明，尚未覆盖具体终端日历应用的人机界面。本次负责人复验实际运行的是项目回读器及测试。

结论适用于本机 IANA 时区数据库、按当地开始日期纳入的有限周规则、固定实际工时、单资源与班表级策略。CSV/ICS 校验对象是 Calendar Fold 自产实例。

Git 对比显示独立终审快照 8eee216 到本次 e6b1382 仅 project.json 发生变化，CLI、引擎、交换层、测试和 README 均对应同一内容。
