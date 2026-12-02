# 合唱分谱台

把指挥手里的 MusicXML 总谱拆成团员可以独练的 MIDI。先看谱中有哪些分部、谱表和记谱声部，再导出需要的组合。所有音轨从同一时刻起算，前奏休止、弱起与末尾留白均保留。

**试听入口**　原创短曲《入拍》含三条练习轨，可直接下载后用 MIDI 播放器打开。[上谱表第一声部](demo/first-entry/lane-001.mid) · [上谱表第二声部](demo/first-entry/lane-002.mid) · [下谱表第一声部](demo/first-entry/lane-003.mid) · [排练时间线](demo/first-entry/timeline.csv)

## 使用

依赖 Python 3.10 或更新版本的标准库。实际验证版本为 CPython 3.12.14。将乐谱从制谱软件导出为未压缩、音乐会音高、已展开反复的 partwise MusicXML。进入本目录执行：

```sh
python3 choir.py inspect examples/rehearsal.musicxml
python3 choir.py export examples/rehearsal.musicxml soprano-practice --lane 1
python3 choir.py export examples/rehearsal.musicxml choir-practice
```

`inspect` 输出序号、分部 ID 与名称、谱表号、声部号及实际发声音符数。相同音高的延音线只计一次起音。按输出序号选择，可重复传入 `--lane`。序号按原始分部 ID、谱表号、声部号的文本顺序排列，换谱后应重新查看。输出目录必须尚未创建，父目录需存在。

- `lane-001.mid` 等文件是标准 MIDI format 0，含速度、排练记号与曲终，可导入 DAW 或由系统播放器合成。
- `lanes.csv` 把文件名对应到源谱的分部、谱表和声部。唱名请根据总谱确认。
- `timeline.csv` 为每一小节与带排练记号的位置列出源小节号、从零起算的四分拍数和秒数。拍数用整数或精确分数，秒数按实际写入 MIDI 的速度计算。

## 跟谱核对

《入拍》的第 0 小节只有一个弱起拍。上谱表第二声部的首次发声应在全曲第 2 个四分拍位置，也就是开头静默 1 秒后。第 1 小节上谱表第一声部的 D5 与 F5 同时发声，F5 提前一拍结束。第 2 小节 B 记号位于第 5 拍位置（2.5 秒），速度由每分钟 120 拍降至 60 拍。跨线的 E5 连续发声，随后另一次 E5 有明确的新起音。三个文件均在 6.5 秒结束。

第二份原创样例《两行应答》使用两个独立分部、6/8 拍和附点四分音符每分钟 60 拍。两个分部的 divisions 分别是 1 和 2。可用同样的命令处理。[两行应答源谱](examples/open-score.musicxml)

## 输入约定

处理音高、半音升降、和弦、休止、backup/forward、跨小节 tie、简单数字节拍器标记与 sound tempo、排练记号。使用精确分数重建时间，小节时长由各分部最大进度与拍号确定；弱起或缩短小节应标记 implicit。无速度标记时使用每分钟 120 个四分拍。输入省略 staff 或 voice 时默认编号为 1，单一声部内的和弦保留全部音。

当前范围是按书写次序演唱的有音高合唱谱。遇反复、房子、跳转、移调、八度线、压缩多小节休止、微分音、无法闭合的延音或无法表示的节奏会报告错误。装饰性倚音略过。歌词、发音、人声合成、踏板、力度、表情速度变化与声部跨谱表追踪不在本次输出范围。通用 MIDI 合成器的声音因设备而异。

## 复验

```sh
python3 research/cursor_probe.py
python3 -m unittest discover -s tests -v
python3 tests/read_midi.py demo/first-entry
# 可选，JDK 17+ 对 MIDI 文件的独立兼容性检查
java research/CheckMidi.java demo/first-entry/*.mid
```

[需求、参照和实现决策](research/brief.md) · [阶段记录](research/iterations.md) · [SMF 回读记录](evidence/v1-decoded.txt) · [JDK 实读记录](evidence/v1-java.txt)

## 单独练某几小节

可按源谱的小节位置截出 MIDI 段落，播放器按循环播放即可反复练习。先列出小节位置，再导出闭区间；列表的 POSITION 从 1 开始，旁边的 MEASURE 保留印刷编号，可区分弱起、重号与非数字编号。

```sh
python3 choir.py inspect examples/rehearsal.musicxml --measures
python3 choir.py export examples/rehearsal.musicxml practice-b --bars 3-3 --lane 1
```

《入拍》中位置 3 对应印刷小节 2 和记号 B。片段从当时生效的 60 BPM 开始；跨入此小节的 E5 在零点重新起音，4 秒后曲终。CSV 秒数和四分拍位置以片段开头为零。[B 段练习 MIDI](demo/section-b/lane-001.mid) · [B 段时间线](demo/section-b/timeline.csv)

## Finale 实谱复验

三份指定版本覆盖弱起、跨谱表和弦及钢琴多声部。离线核查器读取源 XML，按预先核对的拍号和小节长度，逐条计算各谱表、声部的起音、关音；再与导出文件的独立 SMF 回读比较，同时核对全部小节的起点、秒数、速度和各轨曲终。2026-12-01 的运行覆盖 55 小节、18 轨。[逐谱结果](evidence/v3-finale.txt) · [JDK 时长复核](evidence/v2-java.txt)

三个外部文件的 rights 字段均为 Copyright © 2002 MakeMusic, Inc.。仓内样谱与演示 MIDI 为本项目原创；外部实谱与其 MIDI 均仅在临时目录用于验证。要重跑实谱核查，从原站下载下列未压缩的 MusicXML 到同一目录，保留原文件名，再执行 `python3 -B research/check_finale.py 该目录`。核查器首先校对 SHA-256。[Brahms](https://wpmedia.musicxml.com/wp-content/uploads/2021/06/BrahWiMeSample.musicxml) · [Schumann](https://wpmedia.musicxml.com/wp-content/uploads/2021/06/Dichterliebe01.musicxml) · [Fauré](https://wpmedia.musicxml.com/wp-content/uploads/2021/06/FaurReveSample.musicxml) · [出版方示例说明](https://www.musicxml.com/music-in-musicxml/example-set/)

[独立审查、冻结源码与最终复验](reviews/README.md)
