# 毡落下以前 · Felt Intermezzo

一首写给耳机的预置钢琴短曲。低音 D2 落下，右手从 D4 跳到 A4，又退回只比起点高半音的 E♭4。它在三个位置弹同一句话。第二次，毡夺走了句子中间的延音。第三次，金属在音头之后留下另一个音高。最后一次只捡起这句话的前半截，让低音回答。

**[播放全曲 · 40.465 秒](demo/intermezzo.wav)**　[无准备全曲](demo/unprepared.wav)　[只听同一乐句的三种准备](demo/triptych.wav)

从项目根目录执行。现成 WAV 可直接播放。离线重演使用 Python 和 NumPy，首个示例将较短的四击练习谱写入自己的输出目录。

```bash
python intermezzo.py scores/postcard.json out/postcard.wav --chart out/postcard.svg
```

在需要安装依赖的 Python 环境中运行 `python -m pip install -r requirements.txt`。已实测 CPython 3.12.14、NumPy 2.3.5。主程序和验收只依赖 NumPy 与 Python 标准库。

## 跟谱听

![Six timestamped states and contact points](demo/preparations.svg)

| 全曲时间 | 手的动作 | 可听线索 |
|---|---|---|
| 0.00 s | 保持裸弦 | 记住 D4、A4、E♭4，停顿后接 G4、C5、A4。让持续的低音成为听觉参照。 |
| 9.23 s | 两个音区分别放毡 | 同样的音符、力度和时值，听 A4 的尾部如何缩短。低音仍然开放。 |
| 15.38 s | 高音区的毡从 0.25 移到 0.38 | 在一串缩短的音符里寻找仍能穿过毡的分音。下方的半弦毡留在原位。 |
| 20.00 s | 取下毡，换两个金属附件 | 同一句第三次回返。听 A4 锤击过后稍迟升起的非整数倍余音。 |
| 26.15 s | 取走低音区金属，高音区仍有一个 | 留意 C5 的余响如何跨过下一个低音。此处的“低音区”指两个准备区间中较低的一组。 |
| 30.77 s | 取走最后一个附件 | 右手把主题拉开，D2 托住开头。取料前敲出的 A4 留有短暂金属余音。 |

独奏对照带依次在 **0.000 / 8.072 / 16.145 s** 进入裸弦、毡、金属状态。它用第一句六个音符重新合成三次，采用相同增益、空间和触键，没有低音、段落交叠或逐条响度归一化。完整对照则逐音保留所有 57 次敲击及键盘方位，移除全部材料。推荐固定播放音量，先比较句尾，再比较音头。

## 自己演一版

```bash
python intermezzo.py scores/intermezzo.json out/my-take.wav --chart out/my-preparations.svg
python intermezzo.py scores/intermezzo.json out/my-open-take.wav --bare
python make_demo.py out/release
python verify.py
```

复制 [四击小谱](scores/postcard.json)，修改其中的 `a4`（Hz）、`tempo`（四分音符/分）或准备表，再将新谱路径交给同一命令。小谱原本按 A4 = 432 Hz 调弦。将第二个状态的 `x` 从 0.50 改为 0.25，就能用第二击重现第三击的接触位置。[全曲可执行谱](scores/intermezzo.json) 与 [逐音演奏表](demo/performance.tsv) 给出每次敲击的起拍、时值、力度。演奏表另附从零开始的秒数和声部。

- `notes` 的每项为 `[起拍, 音名, 持键拍数, 力度]`。例如 `[0, "D4", 1.1, 0.70]`。首拍为零，C4 为中央 C，可写 Eb4 或 D#4。等起拍音同时奏。每一行都重新触键。
- `states` 从第 0 拍开始，按起拍递增。每个状态完整列出当时留下的附件。未列出的琴键保持开放。闭区间 `low` 和 `high` 含端点；同一时刻每键只允许一件附件。
- `x` 为从琴桥起算的有效弦长比例（0 到 1）；`strength` 为归一化阻尼或耦合强度（0 到 1）。`felt` 对正在响的弦也生效，换料瞬间的振幅连续。`metal` 在敲击时激发三组副共振，已激发的余响可越过取料时刻。
- 支持 A0–C8、A4 = 400–480 Hz、速度 30–240、1 至 500 个音、1 至 100 个状态。单音持键 0.04–24 拍，力度 0.01–1。总谱持键终点最多 180 秒，另有 2.88 秒收尾。空谱、越界位置、状态乱序、重叠区间及输入输出同路径均给出错误。

## 作曲与实现

第一处难点是让位置改变**哪些分音先消失**。第 n 模态的接触强度取 `strength × sin²(π n x)`。合成器逐段积分损耗率，在移毡时延续之前的振幅。每键有至多 14 个轻微非谐的分音，分音内含两根略微失谐的弦。窄窗实测第二分音，见下表。

第二处难点是让金属色可辨，同时保留停顿和尾音。金属附加少量直接弦损耗；每个有附件的音头还能启动 2.71、4.13、6.34 倍基频的有限衰减共振。高音区与中音区的不同位置给这三项不同权重。末段分两次取料，以较稀的织体露出最后一个附件。琴键按音高左右放置，短交叉反射给耳机留出距离。所有输出共享固定增益。完整主录音峰值 −4.548 dBFS。

这些比例和时常数是创作参数。模型描述一台虚拟乐器，工程内全部声音由敲击、弦模态及副共振生成。没有外部录音或采样。

## 实测与证据

首次接受条件登记在 [V0 探查协议](v0/PROTOCOL.md)。[V0 原始录音](v0/node-probe.wav) 和 [原始读数](v0/measurements.csv) 保留了孤立第二模态的结果。V1 用完整合成器生成 PCM，再读回检测；实验条件、测量时间窗和负对照见[试听与验证协议](docs/listening-protocol.md)。

| D4，固定力度与音高 | 第二分音后窗相对前窗 | 2.71 倍基频前窗 |
|---|---:|---:|
| 裸弦 | −9.129 dB | −87.904 dBFS |
| 半弦毡 · 第二分音节点 | −9.128 dB | −101.004 dBFS |
| 四分之一弦毡 · 第二分音腹部 | −42.333 dB | −94.547 dBFS |
| 0.32 弦长金属 | −14.310 dB | −27.512 dBFS |
| 将毡装在 A4，敲 D4 | −9.129 dB | −87.904 dBFS |

`python verify.py` 在临时目录重演主录音、全曲对照、独奏三联、准备图及逐音表，逐字节比较。另测五种位置/材料、持音中途加毡、三个主题的同谱性、六个入口、音量、声道与 CLI 错误输入。可用 `python verify.py --evidence out/measurements` 留存新读数。[分音读数](evidence/pcm-probes.csv)　[分段电平与文件摘要](evidence/release.json)　[FFmpeg 独立解码记录](evidence/ffmpeg-decode.json)

不同 CPU 或数学库可能改变极个别 PCM 样本的四舍五入，逐字节重演以所列环境为基准。所有波形已由 FFmpeg 7.1.5 解码，三联通过 FFplay 的 SDL 虚拟音频设备播放。此环境没有实体耳机，尚无跨扬声器的人耳判断。

## 参照与差距

| 读过的参照 | 原文观察 | 本作对照及当前差距 |
|---|---|---|
| John Cage，《How the Piano Came to be Prepared》 | 回忆盘子会移位，后来用能停在弦间的螺钉与螺栓；一次准备可随踏板得到两种声音。 | 让持音遇到新材料，听众可重演改变前后。虚拟装置固定在设定位置，没有真实物件滑动、踏板或演奏者偶然性。[原文](https://data-johncage.org/prepared_piano_essay.cfm) |
| Wergo / Schott，《Sonatas and Interludes》唱片说明 | 介绍作品的准备表如何指定材料和位置，以及尺寸、安装方式如何改变时值、音色和音高。 | 准备图把安装时刻、琴键范围、位置和强度逐项对到实际引擎。曲中只有两类物件，未刻画接触尺寸、螺纹或弦间拓扑。[发行说明](https://www.schott-music.com/en/sonatas-and-interludes-no318238.html) |
| Jesse Myers，《A Performer’s Guide》 | 作者比较厚薄橡胶、配重、不同钢琴的弦距及螺帽意外共鸣，建议以邻键试听。 | 单键负对照检验准备物对其他键的隔离；完整曲用低声部作听觉参照。邻键物理串振与不同型号琴的偏差尚未模拟。[演奏者手记](https://www.seattlepianoteacher.com/a-performers-guide-to-the-sonatas-and-interludes-for-prepared-piano/) |

由这些实践推得的体验目标，是让听众能够以一条认得出的旋律追踪接触位置和材料。短曲、主题和模型均为本项目原创，参照材料仅作说明。阶段记录见 [工作日志](docs/stages.md)，授权见 [LICENSE](LICENSE)。
