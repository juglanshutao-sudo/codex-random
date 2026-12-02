# Missing Strand · 缺掉的线

一根线从 D 出发，停在 A 上，被几次粗糙的摩擦声剪开。第二章把线拉成滑音，第三章把它折回低处。全曲 36 秒。先用舒适的小音量听一次，记下你觉得线在哪里断开，再看运动谱里的空段。播放设备的音量由你控制。

[听成品 WAV](release/01-missing-strand.wav) · [看有声运动谱 MP4](release/moving-score.mp4) · [看第二章谱页](evidence/plate.png)

| 时钟 | 章 | 聆听位置 |
|---|---|---|
| 0–12 秒 | Needle · 针 | 2.12 秒，持音 A 第一次被短短的擦声取代。 |
| 12–24 秒 | Shuttle · 梭 | 13.54 秒，音高正在向上走。擦声过后，旋律已到新的高度。 |
| 24–36 秒 | Selvedge · 布边 | 26.41 秒，连续两刀中的第二刀。最后一段回到没有缺口的 D。 |

## 不用找点的三次比较

[播放 16.41 秒对照带](release/quick-comparison.wav)。每章依次播放相同小节的**连续干声 → 静默剪口 → 噪声剪口**。0.00 秒开始听持音，6.08 秒开始听滑音，12.01 秒开始听归途的长剪口。每次短暂停顿后重新进入同一乐句。[九个入口时码](release/quick-cues.csv)

## 同一时钟下的录音

四份单声道 32 kHz、16 位 PCM 从同一帧起播，使用相同增益。将游标放在 13.5 秒，依次听三种版本。

- [有声作品](release/01-missing-strand.wav)。实际发声的目标轨与摩擦噪声之和。
- [连续干声](release/02-unbroken.wav)。完整音线，可听到第二章原先写过缺口的滑音。
- [静默缺口](release/03-silent-gaps.wav)。与作品相同的目标声部，剪切处完全静默。
- [单独遮蔽声](release/04-mask.wav)。每次噪声比缺口提早 24 毫秒进入，再晚 24 毫秒退出。

运动谱上方为实际混合 PCM 的短时频谱，频率以赫兹按对数排列。下方两条为对应声部的短时均方根包络，白线指向播放帧开头。声谱的分析窗宽 32 毫秒，视频每 40 毫秒更新一次。逐采样的起止以 [事件表](release/events.csv) 为准，区间包括起点、排除终点。数字文件可以证明剪切，听觉补全由听者自己判断。

## 反面 · 同一根线的四次试织

[播放 16.24 秒《反面》](release/reverse-side.wav)。A、B、C、D 四组依次从 0.00、4.24、8.48、12.72 秒开始。每组把同一个音型连放三次。先听，在纸上标出哪些擦声下面有一根真正持续的线，再揭晓。

四组将两个变量交叉：擦声底下是否留有目标音，以及擦声在目标附近是否有频谱凹口。两种擦声在 180 毫秒剪口内有相同的总均方根，387–493 Hz 内的能量差约 86.6 dB。总能量相同的声音可以有完全不同的音色。记下自己接续线条的感觉即可。[揭晓四组条件及采样位置](release/reverse-key.json)

## 重建与核查

从本目录运行。Python 3.10+、NumPy、SciPy、Pillow，需含 libx264、AAC 的 FFmpeg 和 ffprobe，制谱使用 DejaVu 字体。成品可直接用普通音视频播放器打开。

```sh
python -B render.py
python -B film.py
python -B comparisons.py
python -B reverse_side.py
python -B verify.py
```

[乐谱与音高控制点](score.json) · [逐样本核查](evidence/verification.json) · [创作参照](process/references.md) · [版本记录](process/history.md) · [播放器与听查边界](evidence/playback.md)

旋律、合成音色、噪声、图版均在本项目中原创并程序生成，无第三方录音或采样。单声道保留各对照相同的空间位置。校核可以判断声部是否存在，未进行人群听感实验。

主作品数字综合响度为 −23.8 LUFS，真峰值 −7.7 dBTP。扬声器的声压还取决于播放设备和音量设定。[EBU R128 读数](evidence/levels.txt)
