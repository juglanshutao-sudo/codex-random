# FugueDeck · 模仿复调文本编译器

写一次动机，给每个声部指定进场时刻、音程和速度，即可导出能在 DAW 中继续编辑的多轨 MIDI。一处回答声部需要临时升降音时，可以只改那一次演奏。编译器离线运行，保留原谱和逐音事件表。

**试听《Tide Clock》**。长笛先提出主题，一小节后单簧管低八度回答。第 5 小节拨弦低音用两倍时值演奏同一动机，长笛同时奏出倒影。末小节用 C♯ 引向 D。[MP3 试听](examples/tide-clock.mp3) · [下载 MIDI](examples/tide-clock.mid) · [编辑原谱](examples/tide-clock.fug) · [完整工程 ZIP](examples/tide-clock.zip)

![Tide Clock 八小节逐音时间图，展示三个声部进场、倒影、增时与终止式](evidence/tide-clock.png)

## 从原谱到制作软件

编译仅需 Python 3.10+ 标准库，已在 Linux、Python 3.12.14 上验证。将以下命令在本目录中执行。

```sh
python3 fugue.py examples/tide-clock.fug my-study.zip
python3 -m zipfile -e my-study.zip my-study
```

将 `my-study/score.mid` 导入支持 Standard MIDI File Type 1 的编辑器或播放器。首轨保存曲名、速度和拍号，随后每个命名声部占一条独立乐轨与一个 MIDI 通道。`events.json` 记录每个音的起止 tick、音高、力度、来源行和原动机 token 序号。修改 `my-study/score.fug` 后再次编译即可；验证失败时会指出问题并保留已有 ZIP。源码支持 UTF-8、可选 BOM 与 LF / CRLF，归档逐字节保真。

## 写一段回答

```text
title Mirror at Noon
tempo 96
meter 3/4
motif bell D4:1 R:1/2 E4:1/2 A4:1
voice Lead program=73 velocity=80
voice Answer program=71 velocity=72
place Lead bell at 0
place Answer bell at 1 reverse invert=D4 shift=12 stretch=3/2
```

上例的原动机是三个音和一次休止，共三拍。回答声部从第 1 拍进场，依次奏出 G4、C5、休止和 D5。第一个音的时值为 1½ 拍。命令可用 `//` 添加行尾注释。

| 记号 | 含义 |
|---|---|
| `title`、`tempo`、`meter` | 各写一行。速度是每分钟四分音符数，整数 4–1000。拍号分子 1–99，分母可取 1、2、4、8、16、32。拍号记录在 MIDI 速度轨上。 |
| `motif NAME PITCH:DURATION …` | 音名用 C4、F#4、Bb3 等，中央 C 对应 MIDI 60，`R` 是休止。时值以四分音符为 1，可写 3/2 或 1/3。 |
| `voice NAME [program=N] [velocity=N]` | GM 音色编号使用 0–127（默认 0），力度 1–127（默认 80）。最多 15 个旋律声部，跳过 GM 打击乐通道。名称使用英文字母开头，其后可加数字、下划线或连字符。 |
| `place VOICE MOTIF at BEAT` | 零起算的绝对四分音符拍，接受非负整数或分数。允许提前引用，指令在全谱读完后编排。同一声部的两次进场可首尾相接，各自占用的时间段含休止。 |
| `reverse`、`invert=D4`、`shift=-7` | 逆行把音、原时值和休止一同倒序。倒影音高为 2 × 轴音 − 原音，其后按半音升降。 |
| `stretch=3/2`、`velocity=65` | 每个 token 的时值乘正分数，起点保持指定的绝对拍。力度可按单次进场覆盖。 |
| `tune=2:C#5,4:G4` | 在所有转换后，为这一次进场指定最终音高。序号从 1 开始，始终指原动机的位置，休止也占序号。引用休止、越界或重复目标都会报错。 |

每条 MIDI 轨采用每四分音符 480 tick 的固定网格。所有实际边界须能精确表示；离格时间、越界音高、同声部重叠和无效语法均在发布前报错。谱面使用全曲恒定速度和拍号，单声部承载单音旋律。编译器执行显式的半音变形，调性选择、和声判断和终止式由作者决定。

## 离线渲染与导出核对

```sh
python3 audition.py examples/tide-clock.mid take.wav --soundfont /usr/share/sounds/sf2/TimGM6mb.sf2
python3 -B -m unittest discover -s tests -v
python3 -B tests/verify_export.py examples/tide-clock.zip
python3 -B evidence/workflow.py
```

渲染使用 FluidSynth 2.x 的动态库、带 WAV 支持的 libsndfile 与用户提供的 SF2，按音频采样时钟驱动真正的 MIDI 播放器。输出 32 kHz 双声道 PCM，无需声卡。命令默认限制为 600 秒，长谱可调 `--limit`。演示使用 Debian 的 libfluidsynth3 2.4.4 和 TimGM6mb 1.3-5，未打包音色库。发布试听版对完整 WAV 提高 12 dB，并在 18.7 秒截掉衰减后的静音。复现压缩需 FFmpeg 和 libmp3lame。

```sh
ffmpeg -i take.wav -af volume=12dB -t 18.7 -c:a libmp3lame -b:a 128k tide-clock.mp3
```

校验脚本需要支持源文件直接启动的 JDK 17+，本次验证使用 OpenJDK 21.0.13。它从 ZIP 解出 MIDI，经 Java Sound 独立读回每条消息，再与清单比对全部 4 轨、98 对音符和 209 条消息。工作流脚本解包并撤销末小节的局部修改，验证仅长笛在 tick 13920 的 E5 变回原值，重加修改可复原原谱、MIDI 和事件表。[工作流实测](evidence/workflow.txt) · [独立审查与修复](../_lab/batches/20261201-5abd1a/reviews/p09-product.md) · [迭代证据](ITERATIONS.md)

## 创作依据与参照

服务对象是用文字组织主题及回答、需要试听并交付多轨 MIDI 的作曲者和学习者。以下资料于 2026-12-01 实际阅读，反映公开写作流程；本项目没有进行用户访谈或 DAW 可用性调查。

- **作曲工作流程**。Gran 的实例先选择模仿的音程和进场距离，之后逐步写满声部。《Composing Canons》用实例在回答声部局部升高音符以配合调性。由此确定了绝对进场和单次音高修订两项要求，实际以《Tide Clock》末小节检验。[Gran，§3–4](https://mtosmt.org/issues/mto.24.30.2/mto.24.30.2.gran.html) · [Composing Canons，B–D](https://open.lib.umn.edu/musiccomposition/chapter/composing-canons/)
- **LilyPond**。核对多音符移调、倒影和逆行的文档示例。以变换一次完整动机作为参照，在 FugueDeck 中保留准确的 token 对应。LilyPond 更全面的调式变形和五线谱排版超出本工具范围。[LilyPond 2.26 Notation Reference](https://lilypond.org/doc/v2.26/Documentation/notation/changing-multiple-pitches.html)
- **Alda**。阅读从文本写谱、回放、增加另一件乐器的练习。FugueDeck 支持编辑文本、试听、保存再编译，多声部按绝对拍加入。Alda 的交互式 REPL、实时试奏和丰富表现参数属于不同的创作体验。[Alda Tutorial](https://alda.io/tutorial/)
- **FluidSynth**。阅读并实际调用其非实时文件渲染接口，在独立的音频采样时钟中重新载入导出的 MIDI 和 GM 音色。当前试听依赖本地动态库，设备接线和硬件音源未经验证。[FluidSynth File Renderer](https://www.fluidsynth.org/api/group__file__renderer.html)

编译器、示例乐曲、测试和图表由本项目创作。使用 Python 标准库、OpenJDK Java Sound、FluidSynth、FFmpeg 和 Pillow。参考文档、软件、字体及其商标各归原权利人。TimGM6mb 音色包的 Debian 版权记录注明 Tim Brechbill、David Bolton，GPL-2；发行物包含 MIDI 和它的渲染试听，未复制 SF2 或第三方谱例。[Debian 音色包版权说明](https://metadata.ftp-master.debian.org/changelogs/main/t/timgm6mb-soundfont/timgm6mb-soundfont_copyright)
