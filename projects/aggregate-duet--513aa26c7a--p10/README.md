# 十二音双签

把同一原创音列交给两位演奏者。每六音，两人合在一起恰好奏全十二个音级。你可以试听《桥下两种光》，把第一段低声部由平移形态改成倒影，再用同一份可回读乐稿调整节奏。

[原稿试听 WAV](examples/performance/duet.wav) · [导入音乐软件的 MIDI](examples/performance/duet.mid) · [四个六音分界的证书](examples/performance/certificate.json)

## 先听第一段的两种回答

播放[低声部独奏对照](examples/ab-study/lower-ab.wav)。先听 A 稿 P8；半秒留白后，从 3.714 秒起听 B 稿 I9。A 的头两个音从 MIDI 56 升到 59，B 从 57 降到 54。再放[合奏对照](examples/ab-study/duet-ab.wav)，听 B 稿上声部的第一个音延长后，与同一处低声部的关系。两份试听共用时间轴；[逐音对读表](examples/ab-study/notes.tsv)给出各声部每个音的音级、MIDI 音高、段内起点与发声长度，以及在试听文件中的秒数。

```sh
python3 -B duet.py compare examples/bridge.json examples/answer.json 1 my-ab
python3 -B duet.py compare examples/bridge.json examples/answer.json 2 upper-ab --voice upper
```

对读按相同序号选择两稿中的一段，要求原始十二音列与顺序相同。每稿仍采用自己的速度、节奏和音域。程序先为整曲分配八度，然后取指定段，因此从中途节选也保留该稿与前段的音高衔接。默认独听低声部，可以用 `--voice upper` 改听上声部。每个目录还保留 `A.json`、`B.json` 和两段试听的帧级位置。对读表的 `changed` 标注音级、实际音高、起点、发声时值或速度的变化。`=` 表示这几项相同。比较整段速度时，两稿仍以各自原速播放。

## 写一份乐稿

需要 Python 3.9 或更新版本，只使用标准库。在本目录运行。以下输出名须为新路径，以便保留每次试写。

```sh
python3 -B duet.py pairs examples/bridge.json 1
python3 -B duet.py lock examples/bridge.json 1 I9 echo.json
python3 -B duet.py render echo.json echo-take
python3 -B duet.py render examples/answer.json answer-take
```

用本机播放器打开 `echo-take/duet.wav` 和 `answer-take/duet.wav`。回声稿将第一组六个上声部音的节奏权重改成 `[5,1,1,1,1,1]`。第一音延长到半组时间，后五个音挤进另一半。原稿前六音起点为 0、320、480、640、960、1120 tick，回声稿为 0、720、864、1008、1152、1296 tick。两稿都在 1440 tick 一起进入后一组。两版分别听过后可将导出的 `score.json` 再交给 `pairs`、`lock` 或 `render`。

复制 [原始乐稿](examples/bridge.json)，编辑标题、音列和各段配置。音级以 C=0、C♯=1 到 B=11 编号，每个恰出现一次。MIDI 音高 60 是中央 C。`upper` 指定上声部形态，`pairs` 列出可用下声部，`lock` 将选中的标记写进 `lower`。第一段原稿选择 P2 和 P8，第二段上声部倒影 I9，下声部 RI9 回答。两段之间稍窄、稍低的音域让低声部的音色更靠前。

| 字段 | 单位与效果 |
|---|---|
| bpm | 四分音符/分钟，48–240，全曲恒定 |
| half_beats | 两个六音组各占多少个四分音符，各 1–12 |
| upper_rhythm / lower_rhythm | 各十二个 1–32 的整数，同组六音内按比例分时 |
| upper_range / lower_range | 含端点的 MIDI 音域 0–127，须覆盖该声部用到的音级 |
| sections | 顺序播放的 1–16 段，每段上下声部各十二音 |

输出含两轨乐器、一轨速度的标准 MIDI 1 型文件，每四分音符 480 tick。WAV 为 32 kHz 双声道 16 位 PCM，左偏的玻璃音和右偏的簧音由正弦分音现场合成。MIDI 使用 General MIDI 颤音琴和巴松音色，听感随音源变化。

## 配对规则与边界

先从原始序列每项减首音。`P n` 加上 n，`I n` 将间隔取反再加 n，全部结果模 12。`R n` 与 `RI n` 分别把完整的 P n、I n 倒序。因此 R 和 RI 的下标指倒序前的首音，也等于倒序后的末音。输入形态名连写，例如 `RI3`。程序把音序相同的对称形态放在一行，并列别名。下声部若恰为上声部逐音倒序，即标为“直接逆行”。

逐组六音检验集合互斥，每组两个声部各六个互异音级，由此得到完整聚合。对每声部每一段，在给定音域用动态规划最小化相邻跳距总和，计入上一段末音，等价方案优先靠近音域中点，再按较低的音高序列破同分。节奏按累计权重舍入到最近 tick，各六音分界与段尾严格同步。音符比时槽稍短，尾部留白；证书中的 end 是下一组六音的开始。音域若相交，声部可交叉。

普通音列可能只允许直接逆行。[V0 对照数据](evidence/v0/results.jsonl) 中第二行只有 R7。学生可更换前六音集合，再重排组内音序。工具没有给“哪套配法更悦耳”打分。实际设备的音色、学生用时与作品偏好尚待课堂试用。

## 教学依据与适用条件

休斯敦大学练习册要求学生从组合性质分析进入短曲创作。本工具让学生保留可修改的两种答案，再由实际发声数据核对分析。课件给出作业需求，尚无本工具的课堂节时或学习效果测量。[练习册 PDF，第 58 页](https://www.uh.edu/~tkoozin/Workbook_part_4.pdf#page=58)

music21.serial 提供音列变换与组合关系判断。这里明确保存逆行下标、对称别名，并将选中的形态锁入双声部乐稿。[music21.serial](https://music21.org/music21docs/moduleReference/moduleSerial.html)

Open Music Theory 提供课堂作曲语境，可与六音互补、避免同组音级重复的练习对读。本程序让两个声部采用不同节奏，在共同分界回读聚合。[Composing with Twelve Tones](https://viva.pressbooks.pub/openmusictheory/chapter/composing-with-twelve-tones/)

库内 bell-orbit 取三和弦相对位置，retrograde-room 做逆序延迟，braille-musicbox 采用调性四部配写。十二音双签筛选两个半组各自的集合并保留音序。源码、示例旋律、权重、波形均在本项目新作。参照仅供链接和概念对照，其条款由各发布者管理；运行与导出无需联网、第三方包、音色库或录音授权。

## 验证

```sh
python3 -B verify.py
python3 -B evidence/v1/acoustic.py
```

第一条命令独立枚举形态、通过 CLI 切换配法、重开导出，再按字节解析 MIDI，对照两声部各自音序、时刻、音域、六音聚合、速度与轨尾。还测试重复或缺少音级、过窄音域、节奏长度、输出路径冲突。第二条命令从交付 WAV 的声道混合矩阵恢复两个声部，测量 48 个音符实际基频与峰值。阶段记录见 [开发记录](STAGES.md)。

## 极短音的试听提示

如果音符短到装不下一个基频周期，试听文件会保留起音，播放器中可能只听到短促的“嗒”声。导出会列出 `preview-limits.json`，逐音注明乐段、声部、MIDI 音高、tick、实际发声毫秒和周期数。想听清低音，可放慢速度、增大该音的节奏权重，或提高声部音域。用 `python3 -B evidence/v2/extreme.py` 可重现最短低音测试。
