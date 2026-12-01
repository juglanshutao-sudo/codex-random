# P05 Turn Rest · 独立交付复核

复核人 workflows。冻结版本 `c5ab3e0f`，由 git archive 提取；运行环境 Linux、Python 3.12.14。阅读 README、score.py、windows.py 和 turnrest.py，独立编写两小节大提琴输入。责任人 P05 产品维护者。

**原始结论：需修正。** 一个可机读的延长发音会把原本合格的翻页变成时间不足。冻结版本仍把该处计为合格，且无复核提示。

| 检查 | 输入及实测 |
|---|---|
| 正常及导出 | 小节 17，divisions=2，每分钟 60 个四分音符。先奏 6 divisions，再休 2。小节 18 开新页，先休 4，再奏 4。运行 `python -B turnrest.py turn.musicxml --format json --minimum 3 --first-side right > turn.json`。关闭文件后用 json.load 重开，报告为翻前 1 秒、翻后 2 秒、WINDOW；等于门限可用。改为 left 时无纸页翻动。 |
| 错误 | 在第 18 小节起点额外插入 `<backup><duration>2</duration></backup>`。返回 2，stderr 为 `turnrest: measure 18: backup precedes measure start`。 |
| 实际边界 | 在第 17 小节的有声音符上仅添加 `release="2"`。标准定义为在 divisions 单位下改变音符停止时间。原音符释放延后 1 秒，因此页前 0 秒、页后 2 秒，低于 3 秒。实际为退出 0、1+2 秒、WINDOW、warnings 为空。 |

重现时在两小节外包 `<score-partwise><part id="P1">…</part></score-partwise>`，小节 17 开头设 `<attributes><divisions>2</divisions></attributes><sound tempo="60"/>`。以上时值由相邻的 `note/duration` 提供，休止使用 `note/rest`，音高为 C4。独立试验执行命令为 `PYTHONDONTWRITEBYTECODE=1 python /tmp/workflows-05/check.py`。score.py 中音符区间直接取起音和 duration 终点，未读这两个属性。

建议处理非零 attack/release，或使这些输入带小节号进入人工复核并停止给出可翻结论。复验同时覆盖提前起音、延后释放、零值和普通输入，以及 `--windows-only`。练习谱的预测翻页时间尚无演奏者现场计时。

实际工作依据经独立打开核读。美国国家交响乐团谱务人员的叙述把修理翻页列为排练前工作，MusicXML 明确区分 attack 与 release 对起止时间的作用。[谱务原文](https://iml.esm.rochester.edu/polyphonic-archive/article/your-librarian-and-your-orchestra-just-how-do-the-players-get-the-music/index.html) · [MusicXML note](https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/note/)
