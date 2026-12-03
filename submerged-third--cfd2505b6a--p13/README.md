# 第三部在水下

一首 53 秒的电子室内乐。左边先唱，右边把同一封信换一种口气读出来。八秒后，两条线之间第一次露出一个低音。记住它的四个音 **D–A–F–E**，到末乐章，你可以单凭这句话认出开头。

**[播放立体声成品 · M4A](release/concert.m4a)**　　[分轨试听版 · MKA](release/listening-room.mka)　　[查看导听谱](evidence/listening-score.png)

## 跟着听

| 全曲时间 | 乐章 | 听什么 |
|---|---|---|
| 0:00–0:18 | I　测深线，♩=87 | 左舷的四音呼唤走大跳，右舷在 0:04 接话。0:08 两者重叠，中央逐渐出现 D3、A3、F3、E3，最后落回 D3。 |
| 0:18–0:33 | II　逆向渡口，♩=105 | 右舷先独占前景。0:21 低音把原句倒过来唱成 E3、F3、A3、D3。争渡时门控缩短，明亮的和频断续翻上来。 |
| 0:33–0:53 | III　灯灭以后，♩=71 | 两个载波绕音高中点分开。0:37 开始撤去干声，0:42.52 关闭干声及高侧带的新送入，前句反射再延续约 74 毫秒，随后只有低通支路，最后一个 D3 拖四拍。 |

在 VLC 打开分轨试听版，按 **B** 循环音轨，也可点「音频 → 音轨」。五轨共享时间轴和章节点。先跳到 0:21，依次听「左舷干声」「右舷干声」「双边带乘积」「滤出差频」，最后回到「合奏」。在 0:43 重复切换，就能听见维持低音所需的两条干声仍在源轨里运行。FFplay 中按 **A** 切换音轨，空格暂停，左右键跳转。使用普通音乐播放器时可直接打开第一份 M4A。

![分三乐章的完整导听谱，列出载波、差频及每句起点](evidence/listening-score.png)

## 谱从低音写起

[总谱](score.json) 的每句话先写目标低音、锚定音和时值。I 固定 X，再令 Y = X + 目标频率；II 固定 Y，反求 X；III 写定中心频率，让 X 与 Y 各偏离半个目标频率。于是每章有各自的高声部走向。两条连续相位的正弦分别经过起音、门控、力度和收音，然后直接逐样本相乘。谱面上的休止和换弓会传给乘积，两个源音同时响起的部分才能维持低音。[逐音采样位置、载波及和差频表](evidence/notes.csv)

对于稳态正弦，`sin(a) sin(b) = [cos(a−b) − cos(a+b)] / 2`。乘积轨写入了低侧带及高侧带；保留原乘积，可听见明亮的高声。合奏把低侧带送到中央，对高侧带单设一个较轻的支路。400 Hz 八阶低通提取差频，有限阶滤波会保留微量带外成分。成品中的差频可在 PCM 文件中测量。关于听觉系统是否还能产生额外的主观音高，本作没有做听觉实验。

**两处制作取舍。** 原主题最低音定在 D3（146.83 Hz），让低声仍有歌唱感；更深的八度会把辨认任务过多地交给设备的低频响应。每个音开头做 22 ms 的载波滑移，左右弓使用不同起音时间，给同一波形两种说话节奏。验算窗从音头后约 230 ms 开始，避开滑移、门控和反射；完整乐句的瞬态谱会比稳态图宽。

## 再生与验算

需 Python 3.10+、NumPy、SciPy、Matplotlib、FFmpeg（含 ffprobe、ffplay、AAC 与 libopus）。从项目根执行。三个命令分别重建 PCM 与发行文件、解码测量、绘制两张图。

```sh
python render.py --stems /tmp/third-stems --release /tmp/third-release --evidence /tmp/third-evidence
OPENBLAS_NUM_THREADS=1 python verify.py /tmp/third-stems --release /tmp/third-release --evidence /tmp/third-evidence
python figures.py /tmp/third-stems --evidence /tmp/third-evidence
```

生成的 master.wav 为合奏，x.wav 与 y.wav 为源干声，product.wav 为未滤波乘积，difference.wav 为低通支路。五轨采样率 48 kHz、16 位，均为 2,563,858 帧。合奏包含门控、声像和早期反射，直接加总五轨会叠加重复成分。如仅需制作发行文件，运行 `python render.py`。要在音响设备上播放，运行 `ffplay -nodisp -autoexit release/concert.m4a`。

**验收口径。** 检查三处稳态窗，窗内乘积的和、差频各距谱面值小于 0.03 Hz，差频相对任一干声及其线性和至少高 60 dB，两侧带相差小于 0.02 dB。任一载波非正、目标差频低于 50 Hz、和频到达奈奎斯特频率都会拒绝渲染。另测音间相位衔接、逐样本乘积误差、静音反例、尾声仅留低通支路、无削波和编码解码的一致性。可运行 `python evidence/v0/probe.py` 重做单源静音对照。

| 稳态窗 | 实测差频 | 实测和频 | 线性和在差频处 | 乘积在差频处 |
|---|---:|---:|---:|---:|
| I　8.506–9.206 s | 146.832 Hz | 1321.491 Hz | −138.36 dBFS | −12.74 dBFS |
| II　21.079–21.771 s | 164.814 Hz | 1153.696 Hz | −135.78 dBFS | −12.74 dBFS |
| III　42.753–43.453 s | 146.832 Hz | 1567.982 Hz | −153.25 dBFS | −12.74 dBFS |

尾声的第 2,041,097 帧关闭干声和高侧带的新送入。三组早期反射的最长延时为 157 ms；最后一个超过 0.00004 容差的样点在第 2,044,658 帧。核查从切换点逐样本持续到终帧，以前一句的推子曲线、干声和高侧带独立重建延时线，解释过渡段。导听谱用逐音发送量表示左右呼答的强弱，淡线保留被关闭声部在源轨中的音高。

![三个稳定窗的实测幅度谱，比较干声之和与两干声的乘积](evidence/sidebands.png)

复验读取实际 WAV，使用加 Hann 窗的直接投影和局部峰值搜索；谱图单独以全窗 FFT 作图。六条编码音轨完整解码后，与相应原轨的归一化内积均超过 0.9998。母带 PCM 峰值 0.5143，折合单声道 RMS 0.1371。FFplay 实时播放的双声道与单声道输出也均已捕获并逐样本对齐；运行 `OPENBLAS_NUM_THREADS=1 python playback.py` 可重做这两次回放。环境使用 SDL 磁盘音频设备，耳机及真实扬声器的听感仍需听众确认。[测量原始结果](evidence/validation.json) · [播放输出](evidence/playback.json) · [PCM 指纹](evidence/pcm-sha256.json)

## 创作参照

- Newton Armstrong 的《MANTRA》演出技术指南分开说明演奏控制与环形调制处理。这里借鉴两者可以独立编排的做法，让干声推子关闭之后仍能激励乘积。两条载波由总谱生成，保留了可再生性，也放弃了现场钢琴家的连续控制。[技术指南](https://www.staff.city.ac.uk/newton.armstrong.1/mantra/main.html)
- IRCAM 的《Mixtur》条目列出乐队、四台波形发生器及四台环形调制器的编制。这给了本作编配上的问题：什么时候把调制声交给前景？本作把场面缩为两个纯音和一个乘积，总谱中用逆行与独留回答这个问题。[IRCAM 作品记录](https://resources.ircam.fr/en/work/mixtur)
- Csound FLOSS Manual 将直流偏置与载波残留联系起来，给出两条双极正弦相乘的示例。本作沿用无直流偏置的乘法，再额外保存完整稳态窗、线性和、静音源与有损解码作为对照。[Amplitude and Ring Modulation](https://files.csound-tutorial.net/floss_manual/Release04/Cs_FM_04_ScrapBook/c-amplitude-and-ringmodulation.html)

本作的旋律、配器、音频、谱图和源码均为本项目原创。署名及使用方式见 [许可证](LICENSE.md)。[制作记录](STAGES.md)
