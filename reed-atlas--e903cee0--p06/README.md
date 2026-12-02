# Reed Atlas · 六孔哨笛练习谱

把一首单声部 ABC 转成适合高音 D 哨笛的 A4 指法谱和 MIDI。纸上每列从上往下对应六个孔，列与列之间的距离表示经过的时间。播放的 MIDI 比记谱高一个八度，可以拿高音 D 哨笛跟奏。

[打开示例谱](examples/estuary/sheet-01.svg) · [听示例音频](evidence/estuary.ogg) · [下载 MIDI](examples/estuary/performance.mid) · [查看原始 ABC](examples/estuary.abc)

![Estuary Steps 的实际 SVG 栅格输出](evidence/estuary-page.png)

## 编译与核对

使用 Python 3.10 或更高版本，从本项目目录执行。编译和验证均可离线运行，无第三方 Python 包。

```bash
python3 reed_atlas.py compile examples/estuary.abc practice
python3 reed_atlas.py check examples/estuary.abc practice
python3 -m unittest discover -s tests -v
```

用浏览器或矢量编辑器打开 `practice/sheet-01.svg`，打印时选择 A4、原尺寸。每页最多四行，长曲会有 `sheet-02.svg` 等后续文件。用支持 General MIDI 的播放器打开 `practice/performance.mid`。示例音频由 FluidSynth 读取该 MIDI 文件生成。

`compile` 需要一个新的目标目录，整套输出准备好后才发布目录。改谱后选用新的目录；`check` 用给定原谱重新计算所有制品，错误时列出相应文件并返回退出码 2。用 `python3 reed_atlas.py --help` 查看入口。

## 慢练第 2–3 小节

第二小节的 A 只有十六分音符长。先看谱行下方的数字 1–6，每个数字对齐一个八分音符；A 在数字 2 和 3 之间的小刻度进入，在数字 3 结束。下面的命令把这两小节降到每分钟 45 个附点四分音符，连续播放三遍。纸上只印一遍并保留原小节号，方便回到全谱。

```bash
python3 reed_atlas.py practice examples/estuary.abc slow-study --bars 2-3 --bpm 45 --passes 3
python3 reed_atlas.py check examples/estuary.abc slow-study
```

`--bars` 可给一个小节号或首尾均包含的区间；弱起也占用一个小节号。省略 `--bpm` 会采用原谱速度，`--passes` 的范围为 1–12。练习包的 `practice.json` 保存原始 ABC 字节的 SHA-256、范围、拍速和遍数。`check` 根据它核对选段谱、演奏与原谱出处。一次演奏结尾的休止会保留到下一遍开始。

[选段练习谱](examples/bars-02-03/sheet-01.svg) · [三遍慢练试听](evidence/exercise.ogg) · [练习 MIDI](examples/bars-02-03/performance.mid) · [A4 原尺寸的小节细节](evidence/bar-02-actual-size.png)

## 一段可试吹的谱

```abc
T:Two bars by the river
M:6/8
L:1/8
Q:3/8=68
K:D
D2E F2A | d3 z3 |]
```

每小节六个八分音符。第一个 D 持续两个单位，第二小节的小写 d 是上音区 D，其后休止三个单位。实心圈为闭孔，空心圈为开孔，半圆为半孔；加号表示上音区。自然 C 在低音区使用交叉指法，上音区使用半孔。不同笛型可能适合其他指法。

| 输入 | 支持范围 |
| --- | --- |
| 输入文件 | 一首 UTF-8 曲子，最多 256 KiB；曲头放在旋律前。需要 M 和 K，可加 X、T、L、Q。普通 % 注释可用。 |
| 音高 | A–G、a–g，逗号下移八度，撇号上移八度。记谱 D4–C♯6 均有指法。 |
| 调号 | C、G、D、A 大调，A、E、B 小调，D、E、A Dorian，D、A Mixolydian。支持 Dmaj、Em、Edor、Dmix 等写法。 |
| 临时变音 | ^、_、= 作用于本小节同名音的各八度；到小节线复位。 |
| 拍与速度 | 分数拍号（分子 1–32，分母 1/2/4/8/16/32）、C、C&#124;。缺省 L 根据拍号为 1/8 或 1/16。Q 可用 1/4=96、3/8=68 等，缺省为四分音符每分钟 96。 |
| 时值与休止 | 整数倍、/、//、/n、n/m；z 为有时值的休止符。相等书写时值间支持一至三个 > 或 <。 |
| 小节 | 常规、双小节线、终止线；允许首尾短小节加起来正好一个完整小节。其余必须合拍。 |
| 编译边界 | 有理时值必须能够以最高 32767 PPQN 精确编码。多声部、和弦、装饰音、连音、反复记号及变化拍号会报错。可把反复段展开书写。 |

## 实现与证据

- [notation.py](notation.py) 读取音符、拍号、变音和有理数时值，并标出错误的位置。[engraving.py](engraving.py) 按小节和最短音符安排每行，必要时拆开稠密小节。[performance.py](performance.py) 选择能精确表示时值的 MIDI 分辨率，保留最后一段休止。
- [需求案例、参照与四种纸面设计](docs/design.md) · [阶段结果及复现](docs/iterations.md) · [命令行回归测试及独立 MIDI 解码](tests/test_cli.py)。
- 该项目由本批 P06 负责人开发，独立审查由批次协调方记录。示例《Estuary Steps》是为此项目编写的八小节练习。
