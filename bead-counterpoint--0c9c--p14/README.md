# Bead Counterpoint · 珠列对位

为等节拍合奏挑一个局部变奏。每个声部轮流唱完同一组音符，每一拍也恰好包含全部符号。选两个声部，试听它们只在几个指定拍上交换旋律后的效果。原作《六盏纸灯》含六个声部，低音与钟琴位于不同音区。

**先听。** [低音和钟琴 A/B · WAV](examples/duet-ab.wav) 先演原句，静默一拍后演变奏。第 1、2、6 拍发生变化，末拍低音从 C3 落到 D2。完整配器可导入 DAW，分别打开 [原作六声部 MIDI](examples/original.mid) 和 [变奏六声部 MIDI](examples/variation.mid)。

## 在自己的乐句上试

在本目录运行，需 Python 3.8+ 标准库。每条写文件命令使用新的输出路径，保留原稿。可复制 [原作谱](examples/lanterns.json)，先调整音色、速度、音高或矩阵，再生成第一条变奏。

```sh
python3 bead.py show examples/lanterns.json
python3 bead.py pairs examples/lanterns.json --pair 1 3
python3 bead.py trade examples/lanterns.json 1 3 K my-take.json
python3 bead.py history my-take.json
python3 bead.py render my-take.json my-duet.wav --compare 0 --solo 1 3
python3 bead.py render my-take.json my-ensemble.mid
```

声部和拍号从 1 起算，修订号从 0 起算。第 1、3 行形成两个闭环 `K→M→T→K` 和 `Q→L→R→Q`。选 K 会交换第 1、2、6 拍，共六个单元。可以用同一环上的 M 或 T。若两行只有一个覆盖整段的环，`pairs` 会显示 `whole phrase`，请选择另一对声部。第 1 拍低音从 D2 移到 G2，钟琴从 G4 移到 D4。

**挑另一个走向。** `suggest` 枚举当前修订上的所有单环变奏，求整首各声部相邻音之间的半音距离总和。开放乐句不计末拍到首拍，使用 `--loop` 后纳入这个连接。同分按声部和首个变动拍排序。可以用 `--pair 3 6` 限定可动的声部。原作 182 半音，移动量最小的候选为 158，最大为 202。最后通过试听决定取舍。

```sh
python3 bead.py suggest examples/lanterns.json --goal smooth --top 3
python3 bead.py suggest examples/lanterns.json --goal angular --loop
python3 bead.py trade examples/lanterns.json 3 6 M smooth.json
python3 bead.py render smooth.json smooth-ab.wav --compare 0 --solo 3 6
```

**返回或分叉。** 再次交换原来的符号环恢复原谱音符，同时保留两条实际编辑记录。要从某个历史修订另作新稿，使用 `rewind`。

```sh
python3 bead.py trade my-take.json 1 3 T twice.json
python3 bead.py show twice.json --at 0
python3 bead.py rewind twice.json 1 branch.json
```

## 谱面约定

| 字段 | 内容 |
|---|---|
| `format`, `title`, `bpm` | 固定格式名 `bead-counterpoint/1`、曲名、每分钟 35–260 个四分音符 |
| `palette` | 2–15 个短 ASCII 符号对应互异的 MIDI 音高 0–127 |
| `matrix` | N 个声部 × N 拍，每行、每列各用全部符号一次 |
| `voices` | 行序对应的声部名、从 0 计的 GM program、整数八度移调、力度 1–127。全部实际音高须落在 MIDI 范围内 |
| `moves` | 新谱填空数组。编辑后依次记录行号、锚符号、变更拍号、操作前后谱面 SHA-256 |

每一次交换在被选列上只对调上下两个符号，因此列材料守恒。整环中，上行符号集合和下行符号集合相等，故每个声部的材料也守恒。八度移调或乐器不同会改变某拍实际演奏的音高或音色。逐拍和弦的**符号**多重集是这里的约束。读取旧修订时也会重放并校验全部记录，摘要用于检查前后一致性。

MIDI 为 SMF 1，480 PPQ，每行独立轨道和通道，跳过 GM 打击乐通道。WAV 为 32 kHz、16 位单声道，使用四种简化泛音音色试听音高与声部，GM 音色在 MIDI 播放器中呈现。A/B 两段使用相同配器、音量、拍速和 85% 音长。若两段混音完全一致，程序会提示是相同修订、所选声部未变，还是混音掩盖了声部交换，并在适当时给出独奏声部号。

## 创作参照与验证

- 数学基础采用 Ian M. Wanless 的 *Cycle switches in Latin squares*（2004）的行循环交换，可在符号材料约束下编辑局部。此工具把矩阵行映射为实际声部，以声部和音高差异选择操作。[论文页面](https://researchportalplus.anu.edu.au/en/publications/cycle-switches-in-latin-squares/)
- Sonic Pi 的教程用可重放的命令编辑乐句。这里把节奏、音域和配器置于谱面，用一条命令从同一份记录导出不同修订。[Sonic Pi 教程](https://sonic-pi.net/tutorial.html)
- Audacity 的分轨试听允许只听某几轨。这里通过 `--solo` 固定 A/B 两段的声部组合，在多声部齐奏掩盖交换时可以独奏检查。[Audacity Playback](https://manual.audacityteam.org/man/playback.html)

原创演示谱及 PCM 由本项目生成，未使用外部声音素材。目前对应等时值乐段，连接多段、编辑节奏及混音可在 MIDI 工作站中继续。

```sh
python3 -B verify_core.py
python3 -B verify.py
python3 -B verify_contour.py
```

各阶段的目标与结果见 [迭代记录](evidence/stages.md)，独立审查结果见 [审查目录](reviews/)。
