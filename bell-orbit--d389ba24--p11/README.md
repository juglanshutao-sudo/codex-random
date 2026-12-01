# 钟声伴行 · Bell Orbit

在一个调式中写出旋律，让另外一到八个声部按指定方向与距离，从三和弦中各选一音。把短句倒影、倒序、移调并排列成曲，再把独立音轨交给演奏者或 DAW。作品《After the threshold》用四个乐段演示同一动机如何离开和返回。

[观看 27 秒有声动态谱](demo/after-the-threshold.mp4) · [下载 MIDI](demo/threshold/score.mid) · [打开全谱图](demo/threshold/score.svg) · [逐音核对](demo/threshold/events.csv)

![After the threshold 的三声部谱图](demo/threshold/score.svg)

## 开始创作

运行环境为 Python 3.10+，编曲与导出只用标准库。先复制示例，把 Bronze 的第一项位置从 -1 改成 -2，重新编译。前者在第一个 D4 下方取 A3；后者再向下数一枚和弦音，取 F3。打开新目录的 MIDI 即可在自己的音序器里比较。

```sh
cp examples/threshold.json my-piece.json
python bell.py my-piece.json my-first-cut
python -m unittest -v
```

每次为新版本选择一个新的输出目录。目录中的 `recipe.json` 可作为下一版的输入。CSV 用四分音符 480 刻度记录起音、长度、MIDI 音高、力度、段序和位置。SVG 横向为全曲时间，纵向为音高。标准 MIDI 格式 1 含速度/段落标记轨及逐声部乐器轨，所有休止保留原时值。

## 配方

| 项目 | 写法与音乐效果 |
| --- | --- |
| 音高系统 | tonic 是 MIDI 主音（60 为中央 C）。scale 和 triad 分别给出从 0 起的递增半音偏移，三和弦恰好三个音级。 |
| Motif | 每个条目为 [级数, 拍数]，0 表示主音，-1 表示前一八度的最后一个调式音。null 是休止。拍数可写整数或精确分数，例如 "1/3"。 |
| Section | motif 引用动机名。retrograde 将音和休止连同时值反向；invert 围绕零级作倒影；shift 最后增加指定调式级数。 |
| Voice | voices 第一项唱旋律，后续项目为和声线。program 为 0–127 的 GM 零基音色编号。velocity 为 1–127。range 给定两个含端点的 MIDI 音高。 |
| Position | +1 选音域内严格高于旋律的最近和弦音，-2 选严格低于旋律的第二音。每个声部独立循环，段首重新开始，休止期间保持位置。音域不足时报告段、音序与原因。 |
| Tempo | 20–300 四分拍/分钟，全曲共用。另存新配方可快速比较速度对空间感的影响。 |

示例《After the threshold》以 D 为主音、自然小调为阶梯。Door 短句中的一拍空白把开头的一问和下方回应分开。Ascent 将第二动机抬起两级，Reflection 倒影并逆行，Return 将原动机逆行收束。试听里的钟琴、八音盒、钢片琴分别对应三条同节奏声部。同音区有重叠时，单独静音某轨或看事件账可辨认其来源。

## 需求与参照

创作者常须在规则变化后重新配和声并试奏，再将结果转给谱面或音序工具。music21 的使用文档实际演示了从乐谱数据选择不同导出格式的工作流；LilyPond 文档另以乐谱产生 MIDI 试听。由这些公开工作流推断的窄需求是，保留可改写的规则，同时把每次排列快速导出并逐音检查。未做用户访谈。2026-12-02 查阅了以下资料。

- Arvo Pärt Centre 的《The Sound of Spirit》借《Für Alina》解释两条线及下方最近三和弦音关系。本项目采用逐音映射，并开放多个方向和次序；作品和旋律为原创，未摘录原作。[原文](https://www.arvopart.ee/en/arvo-part/article/the-sound-of-spirit/)
- music21 用户指南第 8 章展示 Stream 写出 MIDI 与 MusicXML，再在外部软件中打开。这里选择事件表与 MIDI 逐音往返核对。成熟谱面交换和编辑功能仍以专门工具为准。[指南](https://music21.org/music21docs/usersGuide/usersGuide_08_installingMusicXML.html)
- LilyPond 的 Creating MIDI files 一节说明同一音乐描述可用于排谱和试听。这里从同一事件序列绘制音高时间图、生成独立音轨，未实现出版级五线谱。[手册](https://lilypond.org/doc/v2.24/Documentation/notation/creating-midi-files)

## 验证与试听

V0 用 C、D、E 三音检验 C 大三和弦的位置选择。上方第一位给 E、E、G，下方第一位给 G3、C4、C4。先验的第二位检查也收入测试，覆盖与和弦音同音时的严格选边。

V1 固定配方得到 32 拍、3 个音乐声部、96 个音。测试通过 JDK 独立 MIDI 解析器重开文件，逐行比较全部 96 音的轨号、起音、长度、音高及力度，同时检查收音配对、总时值和通道。另测倒序休止、不可用音域、精确分数和重开重建的字节一致性。无 Java 时该独立解析用例会明确跳过。参见[测试日志](evidence/tests.txt)。

可选试听渲染器通过 FluidSynth 的采样时钟实际播放 MIDI，写出 WAV。在本次 Linux 环境使用 FluidSynth 共享库与 Debian TimGM6mb GM 音色库。动态谱影片从生成的谱图和 WAV 合成，播放线在 22.857 秒处结束，其后为共鸣尾音。检查了实帧、H.264/AAC 双流和解码电平，并以 FFplay 的 SDL 文件音频端回放开头两秒。环境未连接实物扬声器。

```sh
python render.py my-first-cut/score.mid /usr/share/sounds/sf2/TimGM6mb.sf2 my-first-cut.wav
```

速度轨、音色设置、段落标记和音高输出构成可移植作品；不同 GM 音源的具体钟声、延音与余响会不同。所有音线共享主旋律节奏，此版本聚焦严格相对音级关系。未实现可变速、踏板、自由对位或实时演奏录入。

## 来源与归属

负责人 /root/p11，批次 20261201-d389ba24。代码、曲调、谱图均为本批原创。渲染依赖的 FluidSynth 使用 LGPL，所用 TimGM6mb 音色库由 Debian 以 GPL-2 打包；仓库仅含渲染结果，无第三方音色库文件。方法参考资料仅链接。V1 待独立评审，评审闭环与之后版本以实际报告为准。
