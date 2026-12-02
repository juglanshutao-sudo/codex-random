# 音律排谱器 · Scale Press

为微分音作曲者写的离线排谱工具。用 Scala 音阶确定音高，用整数音级和分数拍写旋律、休止与和弦。一份独立作品可以带到另一台电脑继续渲染，收听者只需能播放 WAV。

**立即体验**（在本目录执行，Python 3.10+）：

```sh
python3 scale_press.py render evidence/river.spress river.wav
```

用音乐播放器打开 `river.wav`。也可以直接播放随附的[《三倍河岸》](evidence/river.wav)。全曲 6.111 秒。开头从 120 Hz 上行，第四拍空一拍，第五拍出现三音和弦，接着旋律越过三倍频周期，结尾落在 60 Hz 低音上。

## 写一段自己的音乐

```sh
cp examples/river.score my.score
# 用文本编辑器改动 my.score，或替换下面的音阶路径
python3 scale_press.py pack examples/river.scl my.score my.spress
python3 scale_press.py inspect my.spress
python3 scale_press.py render my.spress my.wav
```

作品是带版本号的 UTF-8 JSON，内嵌完整音阶与谱稿。只有一份别人发来的 `.spress` 时，也可以直接接着写。以下示例把《三倍河岸》的首音从 120 Hz 改到约 200 Hz。

```sh
python3 scale_press.py unpack evidence/river.spress my-edition
# 用文本编辑器打开 my-edition/piece.score，把「1 -1 0.56」改为「1 1 0.56」并保存
python3 scale_press.py pack my-edition/scale.scl my-edition/piece.score my-edition/revised.spress
python3 scale_press.py render my-edition/revised.spress my-edition/revised.wav
```

`unpack` 要求一个尚不存在的目录，以保护已编辑的内容。恢复的是档案中的两份文本，注释、行序与换行均保留，统一以 UTF-8 写出。导入时带 BOM 或采用 Latin-1 的文件，其原始编码已在首次打包时转换。谱稿或调律无效时，`pack` 会报告问题并保留原有输出文件。

```text
title = 演示
root = 180
bpm = 108
tone = reed
1 -1 0.55
1/2 0
1/2 1
1 .
2 -1,1,3 0.7
```

每行依次为拍数、音级、可选力度。逗号连接同时起止的音（逗号两侧不要留空格），点号表示休止。负音级从根音向下数。力度取 (0,1]，默认 0.76。起拍从 0 数；每行接续上一行，按累计分数拍计算采样边界。标题、根音、速度、音色可省略，默认无题、220 Hz、100 BPM、`sine`。另一款 `reed` 音色由前三个谐波合成。两者均有起音与释音包络。

## 同一乐句换个调律会怎样

先找想对照的乐句。事件编号从 1 开始，休止与整个和弦各占一个编号。下列命令包含第 3 至第 6 个事件；省略 `--events` 会导出整首的两遍录音。

```sh
python3 scale_press.py inspect evidence/river.spress --numbered
python3 scale_press.py compare evidence/river.spress examples/river-variant.scl river-ab.wav --events 3 6
```

播放 [A/B 对照录音](evidence/river-ab.wav)。A 从第 0 秒开始，先听两个单音，再听一次休止和三音和弦。两遍间停半秒，B 从第 3 秒开始。第一个单音从 200 升到 202.5 Hz（+21.506 音分），第二个从 270 降到 252 Hz（−119.443 音分）。最后的和弦仅中间声部上移，另两音维持 120 与 360 Hz。逐个声部可查[原谱拍点与两遍频率表](evidence/river-ab-pitches.txt)。

比较时根音、音色、力度、起释音和每个事件的帧数都取自作品。两份音阶可以有不同步数或周期，B 按候选音阶重新解释所选音级。若决定采用候选调律，执行 `python3 scale_press.py pack examples/river-variant.scl my-edition/piece.score my-edition/variant.spress` 即可连同谱稿保存。

## 音级如何决定频率

Scala 输入依次为说明行、音级数、每个音级的音程，根音 1/1 隐含在内。注释行以 `!` 开始；支持含小数点的音分、正整数比和正整数倍频，接受带音级名称的行、UTF-8 或 Latin-1 编码。最后一行是周期；本工具支持大于 1/1 的周期，周期内按文件顺序取音，允许负音分或非升序。样例把 182.403712 音分与 3/2、2/1、3/1 混写。

设音级数为 N，周期比为 P，`q,r = divmod(d,N)`。在给定频率的根音上，音级 d 的频率是 `root × P^q × ratio[r]`。样例 N=4，P=3。−1 的商为 −1，余数为 3，得到 180 × 2/3 = 120 Hz；+4 得到 540 Hz。音级 1 约 200 Hz，保留了音分和常见半音位置之间的差别。和弦中每个音独立按真实频率合成并平均混合。

| 范围 | 当前支持 |
|---|---|
| 调律与时间 | 1–2048 步、10–600 BPM、固定速度、最长 600 秒 |
| 编制 | 单轨顺序事件，每事件最多 16 音；同一和弦内时值相同 |
| 交付 | 32 kHz 单声道 PCM16 WAV；基频 10 Hz 至 16 kHz 以下，滤去超出奈奎斯特频率的谐波 |
| 编辑 | 文本谱稿，支持整拍、分数拍、小数拍；KBM 键盘映射、MIDI、踏板与独立复调轨暂未实现 |

## 真实需求与三个参照

LMMS 社区的需求讨论明确提出导入 .scl，以及在作品范围内共享调律；后续开发者记录了非均匀音阶和作品级存储的实现取舍。本项目据此把原始调律和音级谱一起存档，供协作者离线试听。该讨论提供需求出处，未作为本工具的用户测试。[LMMS Microtonality #1387](https://github.com/LMMS/lmms/issues/1387)

| 已查阅的项目 | 本工具对齐的具体行为 | 该项目提供的额外能力 |
|---|---|---|
| [Surge XT 调律指南](https://surge-synthesizer.github.io/tuning-guide/) | 指南列出 2/1、3/1、4/1 重复区间。以 SCL 最后一项决定周期并实测跨周期音高。 | Surge XT 提供 KBM 映射、MIDI 实时演奏与完整合成引擎。 |
| [Scale Workshop 作者文档](https://github.com/xenharmonic-devs/scale-workshop) | 支持音分和比值、非八度周期，保存结果后仍能看见实际音高。 | Scale Workshop 包含图形键盘、自动生成音阶、多目标格式导出。 |
| [Helio Sequencer 微分音设置](https://github.com/helio-fm/helio-sequencer/blob/develop/Docs/microtonal-setup.md) | 文档展示内置乐器直接试听微分音作品，外部音源还需设置映射。本工具也提供独立内置音源。 | Helio 提供钢琴卷帘、多轨、键位映射与插件录音。 |

## 验收与证据

```sh
python3 verify.py
python3 -B verify_session.py
python3 evidence/v0.py /tmp/scale-press-v0.wav
```

[V0 预定目标](evidence/intent.md) 和[原始结果](evidence/v0-results.json)保留首次三音实验。固定四音表可跨 3/1 周期，12 kHz 波形直接数过零点得到 540.0351 Hz，约偏 +0.112 音分，尚不能用这套测量证明 0.1 音分目标。V1 更换为从实际 PCM 全频段扫描基频的校验，并增加 SCL/文本谱导入、归档、独立回读、多音、分数拍与可交付声音文件。

[逐次实测数据及错误回执](evidence/v1-results.json)来自验收命令。程序删除临时原稿后，从独立作品重开并重建样例，逐字节核对 195556 帧 WAV；零样本检查验证休止。另建等长的六个单音和一个三音和弦，以 Hann 窗与 Goertzel 法扫描测试信号所在 40–800 Hz，盲选最强谱峰，最后才比较手算值。九个读数相对于 60、120、180、200、270、540 Hz 的最大误差低于 0.001 音分。该精度限于所测长音与频率；极短打击音、音频设备和知觉音高尚无同类测量。命令还检查错误调律、坏谱、版本不兼容、失败保护和非升序音级。

**V2 · 收件人续写。** 独立初审发现，收件人原先得手工解析 JSON 才能取回谱稿。现在用 `unpack` 还原源文，未经修改重打包会重建同一份样例档案。验收将首个音级从 −1 改成 1，删除编辑目录，从新档案重开并解码 WAV。实测首音从 120.000014 变为 199.999986 Hz，后续 177778 帧逐一相同。重复解包、坏谱重打包以及模拟第二个文件写入失败均检查了输出保护。[V2、V3 验收原始数据](evidence/v2-v3-results.json)

**V3 · 在曲中选调律。** Scale Workshop 可试听所设计的音阶，Helio 支持用内置乐器演奏微分音作品。这里把试听放到同一段实际乐句中，让作者在相同演奏条件下比较候选音阶。样例对照的两遍各 80000 帧，间隔 16000 帧纯静音。A 与原录音对应片段逐帧相同，B 的两个单音和结尾三个声部均从解码波形测得，偏差均小于 0.001 音分。相同调律的整曲对照也逐帧一致。当前无声卡，音分与帧数来自信号测量，音色和可辨性有待实际听评。[Scale Workshop](https://github.com/xenharmonic-devs/scale-workshop) · [Helio 调律说明](https://github.com/helio-fm/helio-sequencer/blob/develop/Docs/microtonal-setup.md)

实施用 CPython 3.12.14 标准库完成。用 FFmpeg 7.1.5 的 [ffprobe 解码信息](evidence/ffprobe.json)复核 WAV 容器；FFmpeg 仅用于开发检验。沙箱未暴露声卡，ffplay 的 [ALSA 记录](evidence/playback-device.txt)保留于此。试听感受待有声卡的使用者复核。附带示例、音阶、代码和录音由本项目生成，使用 [MIT 许可](LICENSE)。各参照仅提供链接，沿用原作者的许可。

FFplay 播放 A/B 录音时，经 SDL 软件音频输出完整回收了 176,000 帧，并与 WAV 的音频样本逐字节比较。环境没有物理声卡。[播放器复现命令与输出摘要](evidence/player-output.md)

[独立初审、修正与冻结版本复验](review/README.md)
