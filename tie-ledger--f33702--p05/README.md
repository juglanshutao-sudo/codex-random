# Tie Ledger · MusicXML 延音线审校

排练谱从制谱软件导出后，选中一个音，就可以沿着报告找出它与哪个音共享延音线（tie）。报告并排给出声音标记和谱面标记，逐个列出跨小节、跨谱表、异名同音和同音重叠的端点。编辑可直接按声部、小节与音符序号回到原谱。

## 运行

需要 Python 3.10 或更新版本，仅使用标准库。在本目录执行：

```sh
python3 -B tie_ledger.py examples/33k-Tie-Types.xml
python3 -B tie_ledger.py --json examples/33k-Tie-Types.xml > /tmp/tie-report.json
python3 -B tie_ledger.py --strict examples/33b-Spanners-Tie.xml
python3 -B -m unittest discover -s tests -v
```

可传入未压缩的 partwise MusicXML 或 .mxl。程序读取压缩包清单中的第一份主谱；所有处理均在本地内存完成。退出码 0 表示没有阻断问题，1 表示存在悬空端等错误，2 表示输入无法分析。加 `--strict` 后，须编辑复核的项目也返回 1。JSON 写入标准输出；输入错误写入标准错误。输入 XML 的大小上限为 32 MiB。

## 读一条线

样谱第二小节 E4 的起点位于 `P1/m2/n4`，该小节开始后的 5/2 个四分音符处。G4、C5 随后加入。三个音分别延续到第三小节和弦的相应音符。样谱只写有谱面线，报告因此列出五条 `print-only` 和一个独立的 `let-ring`。这五项用于复核创作意图。查看实际保存的[完整报告](evidence/arpeggio.json)。

- `chains` 给出连续音符引用、所属通道、印刷编号、闭合状态，以及排版延伸点。停后又起的中间音保留在同一条链里。
- `comparison` 按起止音符对统计两个通道的条数。单音起止的反复段线与自由延音（let-ring）另列在 `special`。
- `findings` 列出悬空起点、无对应起点的终点、没有唯一配对的重叠同音，以及需复核的通道差异。歧义列出实际候选音符。
- `locations` 保存原小节编号、顺序号、小节内四分音符偏移、音名、半音数、声部与谱表。m/n 使用从 1 开始的物理序号，重复的小节印刷编号依然可定位。

## 判读边界

按谱面先后次序扫描各声部，按 divisions、backup、forward 与和弦标记重建位置。用精确分数匹配半音音高与微分音，采用 MusicXML chromatic 及 octave-change 的移调数值。两端明确声明不同乐器时分开处理；不同乐器的乐谱保留各自的 part 边界。对于同音候选，依次参考相同声音声部、谱表、起音持续到终点的时刻。候选互相竞争且无法区分时报告歧义。源文件中的谱表与声部重排可能使编辑需要亲自核实意图。

`--pass N` 选择该次演奏适用的 time-only 声音端点，默认第一次。重复、跳房子与跳至尾声的整段播放路径无展开。单音印刷线和自由延音保留原意。分析针对有确定音高的音符，无音高打击乐端点标记为待复核。滑音、连奏记号 slur、踏板和录音渲染均在工具范围外。该工具验证文件中编码的结构；听感和制谱软件导入后的显示需在相应环境核实。

## 需求和参照

1. MuseScore 问题 #26453 记录一次具体往返：分解和弦的四条跨小节延音线在 MusicXML 中存在，重新导入时只显示一条。作者的复现步骤、版本与后续修复均有记录。由此推断编辑需要能独立查看交付 XML 中实际编码的端点。当前命令一次分析一份交付谱，未测量节省的人工时间。[公开问题](https://github.com/musescore/MuseScore/issues/26453)
2. W3C Music Notation Community Group 的 MusicXML 4.0 参考描述异名同音、自由延音、同音符起止和声音/谱面的分工。此处落实双通道与端点次序；完整的渲染样式和反复播放控制属于完整制谱软件的能力。[tied 元素](https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/tied/) · [声音标记](https://www.w3.org/2021/06/musicxml40/tutorial/midi-compatible-part/)
3. LilyPond 的回归谱给出正常、缺失终点和跨声部/异名同音/分解和弦的独立输入及作者预期。这里直接运行了三个原始文件，以具体音符端点验证输出；LilyPond 还检验乐谱实际排版。[独立样谱与许可](examples/SOURCES.md)

另以 Fauré《Après un rêve》的实际 Finale 导出片段检查两通道。两个声部各四小节，声乐第三小节两个 E♭5 的声音线与印刷线均闭合。[实际终端输出](evidence/faure.txt)

[阶段和复现记录](docs/stages.md)

遇到无法区分的同音端点，可查看报告里的候选音符和组内数量。两条起线只有一个终点时，工具会报告至少一条未闭合并返回退出码 1。候选身份不明而数量相等时，默认仅提示编辑复核。较晚的全谱表移调在它的拍位起覆盖旧有的单谱表设置。

[独立评审、问题与复验](docs/reviews/README.md)
