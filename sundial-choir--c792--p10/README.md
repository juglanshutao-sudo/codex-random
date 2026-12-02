# Sundial Choir · 日晷钟合唱

一首 43 秒的生成式钟乐卡农。左边的钟先走，右边的钟高一个八度追上。正午时第三个低声部从中间加入，黄昏时音域下移，只剩三个音和渐远的间隔。可直接播放成品，也可选择种子和乐章生成另一个版本。

[试听 MP3 · 508 KiB](recording/listen.mp3) · [立体声 WAV 母带](recording/sundial.wav) · [带时间的总谱](recording/score.md) · [每次敲击的 CSV](recording/strikes.csv)

| 成品中的时间 | 乐章 | 跟听线索 |
|---|---|---|
| 00:00.100 | I. First shadow | 五口青铜钟，右方答句晚 675 毫秒，开头先听见孤立的左侧敲击。 |
| 00:14.555 | II. The dial at noon | 七口较亮的钟。高、低两个答句分别晚 337.5 和 1012.5 毫秒。 |
| 00:27.707 | III. Afterimage | 三口暗色钟。每行放慢，结尾在低 D 上方补一次八度，留足衰减。 |

## 生成自己的版本

Python 3.10+ 与 NumPy 即可离线合成。安装依赖后，在本目录执行以下命令。选一个尚不存在的输出目录。新目录会在整套文件生成后一次出现。

```sh
python -m pip install -r requirements.txt
python sundial.py --out my-suite
python sundial.py --movement noon --seed 72 --rate 44100 --out my-noon
ffplay -nodisp -autoexit my-noon/sundial.wav
```

默认种子为 1843，默认采样率为 24000 Hz。乐章可选 `suite`、`dawn`、`noon`、`vesper`，可选采样率为 16000、24000、44100、48000 Hz。任何能播放 PCM WAV 的播放器都可试听。FFmpeg/ffplay 仅用于播放、量测及 MP3 压缩。Python 3.12.14、NumPy 2.3.5 和 FFmpeg 7.1.5 生成本页所附版本。所有音色由程序合成。

## 分声部听

把三条音轨从同一零点导入音频编辑器，推子保持在 0 dB，即可切换独奏、静音和全奏。低声部在 15.57 秒附近才开始。三条文件保留相同声像、早期反射、采样长度与母带增益。在正午乐章先独奏高答句，再逐一打开领唱及低答句，可听出同一条快线为何产生三层节奏。

[领唱 · FLAC](recording/voices/1-leader.flac) · [高答句 · FLAC](recording/voices/2-high-answer.flac) · [低答句 · FLAC](recording/voices/3-low-answer.flac)

```sh
python sundial.py --stems --seed 72 --movement noon --out noon-parts
ffplay -nodisp -autoexit noon-parts/stems/2-high-answer.wav
```

`--stems` 把每个活动声部另写成 16 位立体声 WAV，同时在 `edition.json` 中记录路径。例曲分轨随仓库以无损 FLAC 保存。每条轨都只量化一次，直接相加与本例母带至多相差一个 16 位量化单位。按单轨归一化会破坏这些相对音量。

## 从一个音读到另一个音

每个乐章先确定音阶、固定起始主题、脉冲权重、每行呼吸和卡农延时。种子决定穿过每一口钟的单一置换环。每行的每个钟号都沿环前进一步。含有 5、7 或 3 口钟的行分别在 5、7 或 3 次变换后回到原行，每个循环完整进行一次。高低答句按固定时间平移该乐章的领唱，并保留其节奏和音程。黄昏的两次收束音单独记为第 0 行。更换种子影响行间转移，短环可能碰巧重复。

以所附版本的清晨为例，行 1 是 `0 1 3 4 2`，环为 `4 → 1 → 0 → 2 → 3 → 4`，所以行 2 是 `2 0 4 1 3`。CSV 中的 `dawn.2.1.2` 是 `dawn.2.1.1` 的高八度答句。其 `start_frame` 除以采样率后可在任意波形编辑器精确定位。总谱用三位小数显示秒数，CSV 保留整数采样位置。`edition.json` 保存环、行、帧数、整体增益及母带 SHA-256。

每种金属包含八个有独立振幅、频率比和衰减时间的模态。钟号微调高频模态的间距，同时影响衰减与相对强度。撞击以 2.8 ms 起音，频率超过采样率 48% 的模态会跳过。按声部做等功率声像，再加三道短墙面反射，最后整曲以 86.5% 满刻度为峰值目标统一缩放，并为各独奏轨预留防削顶余量。尾声的慢钟约保留四秒余音。三种金属是创作设定。

## 参照与取舍

Hibbert 公开描述了自己在 Wavanal 里识别各个分音、在 Rounds 里生成钟序、再在音频编辑器里改声音的工作过程。这里把敲击清单、音色合成、总谱和分轨放进同一份可重复生成的版本，方便作曲者定位某个进入时刻并单独试听。没有进行正式用户研究。[原作业流程](https://www.hibberts.co.uk/building-a-bell-sound/)

- Bill Hibbert 的 Glossop 第四口钟示例给出 hum 270 Hz、prime 540 Hz、tierce 649.5 Hz 等测量值，并逐层展示高频部分对击音的贡献。这里把 tierce 和高频缘模态纳入随乐章变化的音色。实际钟有更多模态，形状引起的频谱变化也更复杂。[Building a bell sound](https://www.hibberts.co.uk/building-a-bell-sound/)
- 英国教堂钟铃中央委员会的记谱法把位置跳变写成可复查的规则，第 11.B 节以 1234 → 2341 说明单次跳变。本作将全行与改变该行的置换分别写入总谱。它面向电子作曲，允许声部重叠、八度移调和任意循环，未评判塔钟方法的真度。[Framework for Method Ringing, Place Notation](https://framework.cccbr.org.uk/edition2/placenotation.html)
- SuperCollider 的 Klank 用频率、振幅与衰减时间描述模态组，并接受激励输入及全局缩放。本作将这一参数划分落实为离线衰减正弦组，固定一击的起音，使分数和 PCM 可复核。连续激励和实时演奏仍属于 Klank 擅长的工作方式。[Klank](https://doc.sccode.org/Classes/Klank.html)

## 复核

```sh
python -m unittest discover -s tests -v
python evidence/v0_probe.py
python evidence/playback.py recording/sundial.wav
python evidence/check_stems.py
sha256sum -c evidence/v3.sha256
```

测试覆盖完整置换和闭合、不同种子、分乐章的时间对齐、卡农延时与音程、收束音、八个频峰与衰减、静音边缘、声像及重现。最后的播放器探针需要 ffplay/SDL2 的 disk 音频驱动，使用实际播放器的定时音频回调捕获输出。容器没有扬声器设备，感知音质仍需通过上方试听文件自行判断。版本与原始输出见 [验证记录](evidence/STAGES.md)。

项目负责人为本批 P10。程序、总谱及原作录音采用 [MIT 许可](LICENSE)。
