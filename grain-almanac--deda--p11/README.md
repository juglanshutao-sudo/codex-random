# 颗粒年鉴

同一枚“铜片”响三次，在三章中慢慢改变尺度。戴耳机听约 48 秒。[连续播放全套 · M3U8](album.m3u8) 可用 VLC 打开，也可逐章打开 WAV。

| 章 | 听点 |
|---|---|
| [霜齿 · 15 秒](album/01-rime.wav) | 从左侧稀落的亮点进入，约 8 秒处齿距变窄，随后单点又拉开。 |
| [解冻线 · 17 秒](album/02-thaw.wav) | 倒放和降八度的长粒子从两侧叠入。中部 9 秒前后最密，尾部露出单个呼吸。 |
| [退水刻度 · 16 秒](album/03-silt.wav) | 从右侧起，音束渐渐解开为接近等时的脉冲，窗峰从靠后移到靠前，末尾可以听到快起慢落的铜片余音。 |

先听 [4 秒单声道原声](album/source.wav)，再听 [9.6 秒固定条件对照](album/comparison.wav)。每格 2.4 秒，顺序为 Hann 疏、Hann 密、尖窗疏、尖窗密。疏组取密组每四粒的一粒。全格共享增益，同一源帧、音高、声像和 160 毫秒粒长。横向比较留白，纵向比较单粒腹部的宽窄。

[单粒起音对照 · 3 秒](album/attack-study.wav) 每秒两声，三格只改变同一 300 毫秒粒子的窗峰。第一格 45 毫秒就冲到窗峰，第二格约 150 毫秒，第三格约 255 毫秒。三个片段共用增益。第三章的谱面把这一动作倒过来演奏。

## 改谱与重演

已渲染的 WAV 可直接播放。以下命令使用 CPython 3.12.14 和 NumPy 2.3.5。该 NumPy 版本要求 Python 3.11 或更新版。进入本目录执行以下命令，输出目录的上级目录需已存在。

```sh
python -m pip install numpy==2.3.5
python render.py --score score.json --out my-performance
```

复制 [score.json](score.json)，把第一章中 `at=0.55` 的 `density` 从 13 改为 3，另存为 `slower.json`。执行 `python render.py --score slower.json --out slower`，在 8 秒附近听两次演奏，比较两个目录中第一章 CSV 的 `start_frame` 间距。每次使用新目录，保留旧演奏。谱面的字段、时间单位及逐粒复核见 [演奏说明](docs/score.md)。

## 来源与复核

音源为本作以正弦部分音、衰减和慢调频从零合成的三次敲击；合成公式在 [render.py](render.py) 的 `original`。音频与参数谱以 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) 发布。参考作品没有进入音轨。[创作目标及三份参照](docs/brief.md)

```sh
python evidence/probe.py
python evidence/verify.py
python evidence/verify_attack.py
```

后两条需要 FFmpeg 与 FFplay，实测 7.1.5。它用独立进程重演全部文件，检查样本、左右声道、头尾、读源范围、种子隔离与错误谱。另以 FFmpeg 完整解码发行版各条 WAV，再用 FFplay 的 SDL 虚拟声卡试播每条 0.5 秒。此次环境没有实体声卡。[V0 原始记录](evidence/v0.txt) · [V1 复核记录](evidence/v1.txt) · [渲染统计](album/render.json)

V2 改谱检查会报出章 ID、从 0 算起的控制点索引和错误值。试运行 `python evidence/edit_checks.py` 可见拼错字段、密度越界、时间点倒序时如何定位；三例均保留原演奏。[改前](evidence/v2-before.txt) · [改后](evidence/v2-after.txt) · [回归](evidence/v2-regression.txt)

V3 在 partikkel 的起落音形状参照上增加一个可连续写谱的窗峰位置。旧谱省略该字段即可恢复原演奏。独立公式重建三格对照样点，并从 FFplay 数字输出端完整捕获新版第三章及对照。[改前](evidence/v3-before.txt) · [窗峰与播放记录](evidence/v3-after.txt) · [六轨回归](evidence/v3-regression.txt)

## 许可范围

本版本的原创源码未附单独的开源许可证。发行音频与参数谱采用上文的 CC0 1.0。

## 独立验收

复验源码为 `8d4f25592a19`，项目树为 `c05768cfc577`。独立评审的运行条件、原始发现及关闭依据见[评审档案](../_lab/batches/20261201-deda2bae/reviews/P11/)。
