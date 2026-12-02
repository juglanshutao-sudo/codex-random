# P13 对 P08 的独立全流程复核

角色为独立功能、代码及交付评审。没有参加该项目设计或实现。在 /tmp/p13-review/p08 复制冻结 V1，基准提交 5ae09a096459a0c37f49956ece2fe2a26377be8d。查看实际曲线图片、源码、计算模型、错误路径及可运行命令。

- 运行 `python -B -m unittest -v`，8 项通过。运行 `python -B hydrometer.py demo/calibration.csv demo/book.csv`，7 行结果，与快照按字节一致，SHA-256 为 b072aa7107dab14c83298ce100c4eff78699d99c6a6c416f0280ec9981ccf170。`python -B plot.py /tmp/p13-review/repro.csv /tmp/p13-review/out.png` 正常。
- 计算公式共享一个正校正系数，端点与分子符号相符。独立检查原始 13、当前 6、因子 1.04 的中心结果为 1.0068451923，与导出精度相容，实测差约 −0.004155。未验证经验回归对真实酒样的预测能力。
- 优先改进绘图。构造 A、B 两批，前日 08:00 UTC 基线 13 ± 0.1，第二日 10:00、12:00、14:00 测量 8、7.5、7 ± 0.1，仪器 R-A。只给 B 填 1.018 ± 0.003 的实测。常规 CLI 成功输出六行。对生成图调用 Figure.canvas.draw() 后读取横轴，两张图各有五个完全相同的标签 `May 11\n2026`。首批图例仅有 Instrument range 和 Corrected SG，后批次显示叉号但没有说明。应按时跨度显示 UTC 时分、从所有批次收集图例。若能标出实测误差棒，读者也能按图核对 overlap 状态。
- 低频兼容问题。把上述 CSV 的年份替换为 0999，CLI 成功但输出 `999-05-11T10:00:00Z`，图表程序随后报 `Invalid isoformat string: '999-05-11T10:00:00+00:00'`。使用 ISO 格式导出或对限制作一致说明。
- 已检查仪器区间与模型误差的文字区分。交付的样品为演示数据，未独立验证外部需求帖子，也未做仪器实测。建议修复同日刻度与跨批图例后复验此例。

## V3 独立复验

冻结提交 890f901469a3fa15c2786baacc84fa715471b055。在快照复制目录以 `MPLCONFIGDIR=/tmp/p13-review/mpl XDG_CACHE_HOME=/tmp/p13-review/cache python -B /tmp/p13-review/case.py` 重做上述六条记录，并用 Figure.savefig 的检查钩子读取真实图例、误差棒和生成 PNG。两个 UTC 时间轴的实际标签均为 10:00、11:00、12:00、13:00、14:00；全图图例包含 Instrument range、Corrected SG、Hydrometer。B 轴实测三根误差棒，首根端点 [1.015, 1.021]，与给定误差吻合。实际打开生成图确认 A 无实测点、B 有叉号与端帽。年份 0999 保持四位，plot 成功。三个已报问题复验通过。
