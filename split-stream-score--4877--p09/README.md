# 一耳两路

一支 63.568 秒的三幕夜渡小品。先找那个空拍：低、高、低、空。试着敲三下停一下，再把手留给每次出现的高音。中段的回应只有半速。最后两音收在同一音高上，船绳仍一下一下往回收。

在项目目录用支持 FFmpeg 的终端播放全曲，或直接用音乐播放器打开[无损录音](release/one-ear-two-lines.flac)。

```sh
ffplay -nodisp -autoexit release/one-ear-two-lines.flac
```

## 随录音读谱

| 时间（分:秒） | 乐章 | 可跟踪的一件事 |
|---|---|---|
| 0:00.000–0:19.544 | Ⅰ 渡口 | 毡槌落在 D3 附近，四格一组。0:06.640 后高音渐渐脱离低音，0:14.920 换入有第三泛音的簧声，低线沿台阶下行。|
| 0:20.264–0:42.310 | Ⅱ 隔江 | 开头十组越走越急。0:25.164 的铜色击音维持每格 104 ms，此时音程反向收缩。0:30.806 短暂的水声般余振退去，只留下干净的八度灯号。听 0:38.486 低音如何从 A3 回落。|
| 0:43.150–1:03.568 | Ⅲ 回汊 | 硬质泛音先亮起。0:48.650 以后用手指跟随下降的低音；0:55.490 换回起点的毡槌。末组高低音同落 D3，最后的休止留到 1:03.568。|

A 在每组第 1、3 格，B 在第 2 格，第 4 格无新起音。低音共鸣和两侧的短反射属于承载它们的原分轨。艺术段落的休止可以留有尾声。两条声部共用声像，声音没有左右耳分派。[完整 A 轨](release/stem-a.flac) · [完整 B 轨](release/stem-b.flac) · [逐音事件谱](release/events.csv) · [逐句时间点](release/cues.csv)

## 用 7.68 秒拆开灯号

先听[原曲「灯号」](release/cards/fast-12.flac)，记下自己在结尾跟着哪种节律，再听 [A 独奏](release/cards/fast-a.flac) 和 [B 独奏](release/cards/fast-b.flac)。回到原曲 0:30.806，试着只跟其中一条。两个独奏按原位置和音量叠加，逐样本等于这段原曲。

| 每格时长 | B 比 A 高 2 个半音 | B 比 A 高 12 个半音 |
|---|---|---|
| 160 ms · 12 组 | [慢、窄](release/cards/slow-02.flac) | [慢、宽](release/cards/slow-12.flac) |
| 120 ms · 16 组 | [快、窄](release/cards/fast-02.flac) | [快、宽／原曲](release/cards/fast-12.flac) |

横读时只改 B 的频率。纵读时只改格长，等长文件中的音符总数因此改变。四个文件都用 78 ms 中置干声，振幅参数和包络相同，A 固定 220 Hz。比较不同速度时，单位时间的发声占比也会改变。四种条件旨在供人比较，个人听感可以不同。

**个人记录方法。** 固定设备和音量，各听一次，用「三音一组／两条线／来回切换／不确定」记录最后两秒，休息几秒后逆序再听。预期较大音程或较快的条件可能更容易跟住单一声部。若逆序与正序都未出现这种变化，记录这个反例。这里保存的是音频测量和播放证据；听者记录仍为空白。

## 改写与重渲染

Python 3.10+、NumPy 和 FFmpeg 可从乐谱生成全部交付音轨。直接播放预制录音无需 Python。开发环境用 Python 3.12.14、NumPy 2.3.5 和 FFmpeg 7.1.5。

```sh
python3 render.py --score score.json --out my-take
python3 verify.py
```

输出目录必须尚未存在，其父目录必须存在。脚本先在同一文件系统的临时目录完成渲染，再发布成品。输入 [score.json](score.json) 定义三幕、分句、格长与半音曲线、MIDI 低音序列、音色、力度和低音共振的组号（从 0 数）。每组进行一次线性插值。可把「顺水」的末端音程从 5 改为 9，再生成新目录，比较第一章；「灯号」的标定条件由输入检查保护。所有导出的分轨以同一帧开始。24 kHz、双声道、16 位无损 FLAC。两张 CSV 以帧记时，除以 24000 即为秒。

## 参照、取舍和权利

- Auditory Neuroscience 的 ABA 演示允许同时改变速度与音程，并以三音节律和两条速度不同的线索描述可能的听感。本作品将两项参数写成曲线，另保留四个固定条件；听者不能在录音中连续拖动参数。[Streaming in the Galloping Rhythm Paradigm](https://auditoryneuroscience.com/scene-analysis/streaming-galloping-rhythm)
- Steve Reich 在《Drumming》的作品说明中写到，人声把马林巴合奏中隐现的纹理唱出来，还谈到在音高与节奏持续时更替音色。这里让同一个三击动机穿过四种击音，并提供可单听的分轨。与现场合奏相比，电子录音的微时值由乐谱锁定。没有使用原作录音或谱例。[Drumming · Composer Notes](https://stevereich.com/composition/drumming/)
- Csound 的 adsynt 通过分音相对频率、相对振幅来组织复合音色。本作采用独立实现的正弦分音和不同衰减率，并给琴体加短反射。每种音色的分音表固定，变化范围小于可在控制率持续调制分音的合成器。[Csound 7 · adsynt](https://csound.com/manual/opcodes/adsynt/)

本项目许可中的 Software 包括新写的曲谱、音频、脚本和说明，均采用 [MIT 许可](LICENSE)。没有使用外部采样或乐器音源。外部参照权利归原作者。

## 实验与版本

- **V0** 先写了[可证伪的工程协议](evidence/v0/protocol.md)，再制作两种音程的小样。原始分轨、混音、[频率和空拍实测](evidence/v0/result.json)与可复跑脚本都在同目录。结果支持用统一采样时钟和独立整数量化的分轨进入三幕制作。
- **V1** 将十句 306 次击音演成两条同长声部，输出全曲、四个条件及干声独奏。9 个 FLAC 均已解码。完整分轨和灯号节选的逐采样误差为零，重渲染文件逐字节一致，近宽两个 B 音的有声 RMS 差约 0.0003 dB。无效格长和已有输出路径均已测试。[复验记录](evidence/v1-verification.json)
- 整曲已实际用 ffplay 播放至 SDL 磁盘音频设备。回读输出包含全部 1,525,632 帧，与另一条 FFmpeg 解码路径逐字节相同。环境没有物理音频设备，未进行耳机监听或人体感知验证。可运行 `python3 evidence/playback/check.py` 复验该播放路径，约需 64 秒。[播放实测](evidence/playback/v1.json)

V2 将「灯号」中的基准低音锁定为 MIDI 57（220 Hz）。独立评审给出的 MIDI 69 变形现在会在写音频前退出并注明条件。预制九个 FLAC 的解码和重建均已复验。[校正记录](evidence/v2-reference.txt)

V3 可生成不透露条件名的个人听辨夹。运行 `python3 listening.py 1 my-listening`，按 play.m3u 顺序听八段，在 notes.csv 记下每段最后两秒听到的组织方式。两轮之间自行暂停，完成后打开 open-after-listening.csv 对照。将场次号 1 至 4 分给四次不同记录，第一轮的首位和相邻次序均衡，第二轮逆序重听。每段均从发行对照卡逐字节复制，空记录不会产生听感结论。[四种次序实测](evidence/listening-orders.txt)

[独立初审、终审及受审提交](reviews/README.md)
