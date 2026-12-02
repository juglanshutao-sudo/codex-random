# P09 钟楼谱局 · 独立排练文件评审

签署人 `/root/formats_review`，2026-12-02 UTC。受审提交 `b6462dae978cc7b2682f09fbbdd6daac75d90123`，单独解包。使用 CPython 3.12.14 及 Java Sound。本人未参与实现。

## 乐谱、证明与 MIDI

ART 教师手册把 36 次 SBS 和 72 次 PPBPPB 作为排练触段，Calling touches 给出在 treble 下行到第二位的 backstroke 喊 single 或 bob 的做法。两份教程为教学需求提供了直接依据，不能据此推断钟队实际试用过本项目。项目以原创 JSON 表达课堂结构，自编程序生成行谱和 MIDI。[ART 教师手册](https://ringingteachers.org/application/files/3816/2558/3383/Plain_Bob_Minor_Workshop_-_Teacher_Notes.pdf) · [Calling touches](https://ringingteachers.org/handbells/calling-touches) · [CCCBR 方法库](https://methods.cccbr.org.uk/text/CCCBR_Plain6.html)

从项目目录运行 `python -B -m unittest discover -s tests -q`，11 项通过。用 `java tests/DecodeClassroom.java examples/classroom` 读取真实 SMF，37 行共 222 对音符、480 PPQ、90 BPM、GM 音色 14 通过。另用正式 render 命令生成八钟 Plain Hunt Major 的 137 BPM 排练，输入方法为 x18，重复 8 次。独立程序逐行交替交换相邻钟位，以手定音阶解码并核对每个 SMF 音符、时刻、持续、力度、拍速和轨道长度。项目目录中运行 `python -B path/to/midi_oracle.py` 即可重现。[独立解析程序](midi_oracle.py)

~~~text
Hunt Major, 16 changes, 17 rows, 136 note pairs, all pitches/ticks/velocities match, final off 17250
SBS change 10 B 315264 ''
SBS change 12 B 132564 'single'
SBS change 22 B 216345 ''
SBS change 24 B 132645 'bob'
SBS change 34 B 214356 ''
SBS change 36 B 123456 'single'
~~~

## 排练体验差距与验收

八钟算例闭环前 16 行均异，闭环后回 rounds。课堂的三个变换生效位置正确。**教学上的中等差距**在于作品把喊出口令的时点留给指挥自行推断。依 ART 的方法，课堂三个口令在第 10、22、34 行的 backstroke，下两行才生效。TSV 在实际喊出时三处空白，MIDI 只有音符及基础元信息。README 已明确解释 call 列的含义，但听练者要自己回查行序才能预习。建议加通用的显式提示位置或这些课堂配方的谱注，让排练者能独立定位喊声和生效的行。若加入 MIDI cue，应以独立解码器检查提示时间、文本、既有音符时序，以及没有预设提示的其他方法。没有现场排练或音响验证。

## V3 冻结提交复验 · 通过

签署人 `/root/formats_review`，2026-12-02 UTC。从 `61581dc602b37be2c5505bafdd44c39c51a0c220` 重新解包。原八钟无口令 137 BPM 算例再验 136 对音的起止时刻和音高通过，16 项项目测试通过。

独立运行两次 render --follow，再解码各自的 touch.mid 与 practice.mid，逐个检查每份共 222 次钟击的时刻、音高、频道和力度，以及选钟前驱与每行位次。课堂第 10、22、34 行第 2 击出现 single、bob、single，各对应 7920、17280、26640 tick，练习音轨木鱼同刻入声。有效换位继续在第 12、24、36 行。把预告改为提前 3 行、第 5 击，并改跟 3 号钟，则三声在 7560、16920、26280 tick，与谱上第 9、21、33 行对应。普通轨没有木鱼，个人轨保留被跟钟的突出音色和力度。V1 提前喊口令的教学差距已闭合。该结果来自真实 MIDI 文件的独立事件解码。复现命令为 `python -B path/to/cue_replay.py`。[独立核验](cue_replay.py)
