# Vowel Glass · 元音玻璃

《出窑以后》是一首 8.96 秒的独奏。第一口气渐渐聚成 D–F–A 三音，停顿后两下短促的触音把旋律推向高处。最后的回答逐渐失去音高，只留一道暗下去的气流。[听完整作品](performance/voice.wav) · [对照原谱](examples/after-the-kiln.vgs) · [逐点看参数](performance/trace.csv)

## 试听、改谱、再演奏

可直接下载 WAV，用任意支持 PCM WAV 的播放器试听。作曲和渲染在本地完成。以下从本项目目录运行，需要 Python 3.11 或以上，验证环境使用 NumPy 2.3.5、SciPy 1.17.0。

```sh
python -m pip install -r requirements.txt
python vowel_glass.py examples/after-the-kiln.vgs takes/first
cp examples/after-the-kiln.vgs my-piece.vgs
```

用文本编辑器打开 `my-piece.vgs`。例如把 0.88 秒一行的 `o` 改成 `i`，让第一次吸气提早变亮。保存文件，再运行下面一行。每个输出目录保留该次演奏的 `voice.wav` 和 `trace.csv`，便于轮流播放、比较。输出目录须为新目录。

```sh
python vowel_glass.py my-piece.vgs takes/brighter
```

[《霜面》](examples/frost.vgs) 在 2.32 秒内将气流穿过一个自定义元音 `ice`，短暂显露音高。[《杯沿三击》](examples/three-taps.vgs) 用 1.54 秒示范三个纯周期音、短起音和独立释放。两个文件可作为新作的起点。

```sh
python vowel_glass.py examples/frost.vgs takes/frost
python vowel_glass.py examples/three-taps.vgs takes/three-taps
```

## 试听同一口气的两种写法

[播放 A/B 对照](audition/audition.wav)。先听原谱在吸气后从 /u/ 打开至 /o/，隔 0.30 秒再听同段把嘴形拉至 /i/。原谱 0.88 秒的节点在试听文件中分别落在 **0.54 秒**和 **1.82 秒**。此时两次的基频都是 146.83 Hz，第二共振峰分别是 850 和 2270 Hz。[亮色改谱](examples/after-the-kiln-bright.vgs) · [逐点对照](audition/comparison.csv)

要比较自己的两个版本，给出两份谱、起止秒数和一个新目录。

```sh
python compare.py examples/after-the-kiln.vgs examples/after-the-kiln-bright.vgs .34 1.32 takes/compare
```

程序各自渲染完整曲谱，再截取同一个左闭右开时段。这样每份谱都保有此前的声源相位、滤波器余振与种子气流。两段各自的首尾施加相同的 5 毫秒淡入淡出，保持原演奏电平，中间加入 0.30 秒静默。试听段要在两份乐谱共有时长内且至少含 240 个采样。连续时间边界向上对齐到第一个达到该时刻的样本。

输出包括可播放的 `audition.wav`、记录谱文件名与哈希、区间、静默长度和差值 RMS 的 `cue.json`，以及并排列出两谱参数的 `comparison.csv`。表中 `score_seconds` 是乐谱时间，`a_frame`、`b_frame` 是试听文件中第一个达到该谱时刻的采样编号，终点行指向片段尾后的边界。对比多个节点时，可以用任一采样编号除以 24000 查找对应的试听位置。

## 记谱

```text
title 轻声练习
seed 42
vowel silver 400 2100 3600
# 秒   元音    音高Hz   强度   有声比例   颤音音分
0      u       146.83   0      .10        0
.45    o       146.83   .75    .90        8
1.10   silver  220      .67    1         24
1.60   i       220      0      .08        0
```

每行是该时刻要达到的状态。两点之间采用三次平滑插值，经过控制点时参数斜率为零。音高按音程变化，其余参数按数值变化。一个状态需要停留时，在后面的时刻重复同样的数值。

| 字段 | 单位与可用范围 |
| --- | --- |
| 时间 | 秒，由 0 开始，至少两个控制点，相邻至少 0.01 秒，终点最长 32 秒 |
| 元音 | 内置 a、e、i、o、u、ae；在首个控制点之前可命名新元音，依次写入严格升序的 F1、F2、F3，各在 160–6500 Hz |
| 音高 | 55–550 Hz，作为周期激励的基频 |
| 强度 | 0–1，控制演奏力度。输出有固定余量和软饱和 |
| 有声比例 | 0–1，在随机气流与周期声源之间作等功率交叉混合 |
| 颤音 | 0–85 音分，每秒振动 5.2 次，围绕基频变化 |

`seed` 接受 0–4294967295 的整数，控制气流的随机序列。一段全有声的乐谱完全使用周期声源。UTF-8 文本允许空行和 `#` 行内注释。轨迹以 10 毫秒为间隔，并另含谱上所有控制点和终点。列 `exciter_hz` 给出加颤音后的瞬时基频，`f1_hz` 等三列给出共振中心。音频是 24 kHz、16 位单声道，时间点按谱中的十进制值精确区分，包括 10 毫秒网格附近的控制点。音频收录所有满足 0 ≤ n/24000 < 谱面终点的样本，帧数向上取整，封装时长至多多出不足一个采样周期。控制插值与声音处理使用双精度浮点。

## 声音如何形成

周期激励的谐波振幅随序号衰减，6–7 kHz 之间逐渐收掉。程序为基频积分并保持连续相位，再用谱上指定的有声比例混入种子产生的噪声。三个并联谐振器各有独立中心，固定带宽依次为 90、112、154 Hz。每个采样时刻旋转至共振器的参考相位，以模小于 1 的极点衰减，再旋回。这样中心移动时可以保留前一时刻的振动。首尾各用 6 毫秒柔化样本边界。代码和示例谱、元音预设、作品均为本项目编写。

艺术目标是让一条连续的声道变化本身成为可写、可编辑的旋律声部。作品使用合成声源和作者设计的元音色彩，实际元音感受会受音高、音箱和听者影响。这里提供的共振频率是演奏控制值；实际能量还受基频的谐波位置影响。输出为单声部，当前乐器的演奏尺度是数秒至半分钟的小品。

## 参照与取舍

| 已查看的原始材料 | 落在本作品里的机制 | 与参照的能力差距 |
| --- | --- | --- |
| Praat 官方手册中 KlattGrid 的 source、vocal tract filter 和 minimal synthesizer 小节 | 乐谱分别控制基频、有声与气声成分、口腔共振，并导出各时刻的目标值 | Praat 还有鼻腔与声门下部的共振、反共振和多种声门参数。[KlattGrid 手册](https://praat.org/manual/KlattGrid.html) |
| Csound 官方 fof 手册及 alto a→i 的五峰合成示例 | 让基频和随时间移动的共振中心相互独立，使用可听作品及频谱测量作验证 | fof 用可重叠的正弦短脉冲构成峰形，允许直接塑造脉冲的升降时间，本作品使用递归谐振。[fof 手册](https://csound.com/docs/manual/fof.html) |
| STK 的 VoicForm.cpp，查看 setPhoneme、controlChange 和 noteOn | 为谱作者暴露有声比例、元音选择和颤音，并提供重复运行的合成气流 | STK 有四个可扫动共振器和实时控制，Vowel Glass 采用离线谱面与三个共振器。[VoicForm 源码](https://github.com/thestk/stk/blob/master/src/VoicForm.cpp) |

以上比较来自手册及源码阅读。没有运行过这三个参照乐器。本项目不含录音、训练步骤或真实个人声线样本。

## 核验

```sh
python evidence/probe_v0.py
python verify.py
python verify_timing.py
python verify_compare.py
```

技术试验让单个极点从 600 Hz 移到 1850 Hz，再用白噪声测量两端峰位。成品核验通过公开命令重渲主作品和两个练习，比较 WAV 与 CSV 字节，进行一次谱面修改，测量元音驻留时的三个峰位，检查首尾、响度、持续时间和无效输入。日志保存在 [V0 测量](evidence/v0.json)、[V1 测量](evidence/v1.json) 和 [播放与响度记录](evidence/playback.txt)。[阶段记录](ITERATIONS.md)

封装 WAV 可用系统播放器打开。这里以 FFmpeg 独立解码、EBU R128 数字响度测量和 SDL 虚拟音频设备播放作为复核；当前环境没有物理声卡。

主智能体另用 Chromium 156 的 HTMLMediaElement 播放全部 8.96 秒，90 个采样窗中 88 个含有超过 0.001 RMS 的信号。这些结果验证了播放链，主观听感和元音听辨尚待有声环境核对。

[时间点反例和修复数据](evidence/v2.json) · [A/B 截取、声样和控制复验](evidence/v3.json) · [对照音频独立解码与播放](evidence/v3-playback.txt)
