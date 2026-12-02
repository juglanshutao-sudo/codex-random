# Fretwalk · 一段旋律，几种走法

吉他手把一段旋律移到另一根弦，眼前的音可能更好按，下一拍却要换把。Fretwalk 为整句音乐寻找代价最低的几份不同指板谱。它保留乐谱中的音高、时值、休止和小节，标出每个音的弦、品和手的位置。换调弦或调高跨弦代价，就能用同一句旋律比较几种取舍。

从本目录运行，要求 Python 3.10+，仅用标准库。下列示例采用常规六弦吉他，弦 1 是高音 E。

```sh
python3 -B fretwalk.py examples/frere-jacques.mel --routes 1
python3 -B fretwalk.py examples/frere-jacques.mel --routes 3 --format json > /tmp/frere.json
printf 'G4 A4 B4 G4 | R:1/2 A4:3/2\n' | python3 -B fretwalk.py - --tuning G4,C4,E4,A4 --frets 12 --span 3
python3 -B -m unittest -v
```

[完整旋律](examples/frere-jacques.mel) · [实跑生成的八小节谱](evidence/frere-jacques.tab) · [阶段记录](ITERATIONS.md)

## 读写旋律

用空格隔开音名，写出八度，中央 C 是 C4。接受升降号（如 F#3、B♭2）、休止符 R、小节线 | 和分号至行尾的注释。可在音名或休止后加拍数，例如 G4:1/2 为半拍，D4:3/2 为一拍半，一拍为四分音符。省略时值时取一拍。小节线由输入指定，不检查拍号。首尾可各加一条小节线；连续两条会报告行号。需要休止一整小节时显式写出时值，如 | R:4 |。可省略小节线，输出按最多 16 个事件折行。小节中的列按事件等宽，每列上方标有拍数。

默认把音名当作实际发声音高。若输入是经典吉他高八度记谱，传 `--transpose -12`，表中继续显示原音名，JSON 的 midi 是实际发声音高。调弦总是按实际音高、按物理弦 N 至 1 输入，允许回入式调弦和同音弦。输出从弦 1 向下，数字 0 表示空弦，pos 为左手把位。休止保留拍数，前后两个被弹出的音仍按相邻音计算动作。时值不改变动作单价。

## 保留自己想弹的音色，并把成谱带走

将 E4 改为 E4@1，可以指定这一拍使用第一根弦。其余音会围绕这个选择重新优化；同时指定时值时写 E4@1:1/2。固定到不存在的弦或该弦够不到的音会提示小节、事件与弦号。例如下句自由选弦时最优成本为 7，指定 E4 用第一弦时变为 8，首个 C4 也从第三弦第五品改到第二弦第一品。

```sh
printf 'C4 D4 E4@1 C4 | R:1/2 Bb3:3/2\n' | python3 -B fretwalk.py - --routes 1
python3 -B fretwalk.py examples/frere-jacques.mel --format musicxml --pick 2 > /tmp/frere.musicxml
```

[可在记谱软件中打开的第二条路线](evidence/frere-jacques.musicxml) 包含八小节、实际调弦、谱线、音高、节奏及逐音弦品。把位、动作成本和固定弦标记保存在 JSON。MusicXML 保留同音异名和升降记号；输入移调时按发声音高用升号重拼。任意正分数的拍值按整数 divisions 精确表示，并用音符类型、附点或连音时值比例表示谱面节奏。原始短句无拍号，导出为自由节拍，沿用指定小节线。MusicXML 4.0 的书写八度限于 0–9；超界时提示所涉音高。缺省导出第一条路线，`--pick` 指定第几条；若该谱仅有一条走法，选第二条会收到明确提示。[W3C 指板谱交换示例](https://www.w3.org/2021/06/musicxml40/tutorial/tablature/)

## 选择和比较路线

`--frets` 指最高品（含），`--span` 是同一把位可覆盖的连续品数，把位 p 可按 p 至 p+span−1 品。空弦允许手停在任一把位；初始把位自由。弦数限 1–12，最高品 0–36，跨度 1–8 品。相邻状态的成本为以下三项之和，权重分别由 `--shift`、`--cross`、`--reach` 设置为非负整数。

| 项目 | 单位 | 缺省单价 |
| --- | --- | --- |
| 换把 shift | 相邻音把位之差的绝对值，首音为零 | 3 |
| 跨弦 cross | 相邻音弦号之差的绝对值，首音为零 | 2 |
| 伸展 reach | 每个按弦音超过把位第二品的距离，max(0, 品号−把位−1) | 1 |

默认示范的第一条路线固定在第五把位，跨弦距离合计 12，伸展合计 14，总代价 38。把 `--cross` 改大，会更偏好同弦；手的大小、音色偏好、速度以及演奏技法会影响实际感受，这些单价是可调整的创作偏好。输出给出每个候选的具体位置。模型不指定手指、按弦力度或复音和弦。

每层枚举能演奏当前音高的 (弦, 品, 把位)，在前后两层之间连边。保留到每个状态的 K 个不同弦序前缀，先合并同一弦序的不同姿势并取最低代价。固定输入音高后，弦序唯一决定品号；从同一状态接相同后缀时所有前缀的相对成本不变，因此前 K 个保留项足够。最后再对终点合并，按总代价给出最多 `--routes` (1–12) 个不同谱；同价时选择确定性代表。JSON 保留每音动作单位、拍数、所有代价权重，方便再次核对或比较。

## 依据、参照与许可

2026-12-01 查看了以下原始资料。MuseScore 手册记录了把一个或几个音原音高移到相邻弦的实际操作，以及空闲、音域的限制。这里据此推断逐音操作不能直接回答如何给整句选走法。可观察的改善是在相同调弦下直接导出若干完整路线及其成本；未进行演奏者访谈。[MuseScore Studio 手册](https://handbook.musescore.org/idiomatic-notation/guitar/entering-and-editing-tablature-notation)

阅读《An Algorithm for Optimal Guitar Fingering》方法章节的分层图、换把状态和空弦例子。Fretwalk 实现了每个把位的空弦，以及多个同音序异弦谱的排名；论文还讨论手指及教师评估，本项目没有校准生理舒适度。[论文 PDF](https://www.diva-portal.org/smash/get/diva2%3A668903/FULLTEXT01.pdf)

查阅 W3C MusicXML 4.0 弦号约定，采用传统吉他从高音侧物理弦开始编号的方向。与 MusicXML 完整记谱相比，手写格式用于迅速改一句，MusicXML 导出一个单声部 TAB 声部，JSON 另存每音的把位和评分依据。[MusicXML 弦号](https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/string/)

示例是公版法国轮唱《Frère Jacques》单声部旋律的独立 C 调转录；曲目页面记载约 1772 年手稿及 1811 年印本。仓库不含现代编配、歌词和扫描图。Python 实现、示范排谱与测试均为本项目编写，工具为 Python、shell、文献检索及源码检查。[IMSLP 曲目及早期来源](https://imslp.org/wiki/Fr%C3%A8re_Jacques_(Rameau,_Jean-Philippe))

项目 20261201-fe49a5ab-P11，负责人 /root/p11，目录 fretwalk--fe49a5ab--p11。以同一首歌的真实导出、独立穷举排名、回入式调弦与不可达音诊断为验收条件。
