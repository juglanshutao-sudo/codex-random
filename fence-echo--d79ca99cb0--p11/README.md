# 会唱歌的围栏 · The Singing Fence

一场 **1 分 19 秒**的双人步行打击乐。一个人走着敲击，另一个人从两耳之间听。第一段沿等距木条认出一个音型，第二段走到一扇缺失的门，第三段在两种疏密的接缝折返。所有敲击由本作合成。

用本地播放器打开[三乐章连续播放列表](listen/The-Singing-Fence.m3u)，或点下面任一音轨。[三页走位谱（PDF）](walking-score.pdf)可横向打印。上半页画出表演者、听者与每根木条，下半页按秒记下四种敲击。圆点大小表示力度，平面坐标以米计。

| 乐章 | 完整立体声 | 单听直达声 | 单听围栏回声 |
|---|---|---|---|
| I　Comb · 齿梳 | [23 秒](listen/01-comb.mp3) | [直达](listen/studies/01-comb-direct.mp3) | [回声](listen/studies/01-comb-returns.mp3) |
| II　Missing Teeth · 缺齿 | [26 秒](listen/02-missing-teeth.mp3) | [直达](listen/studies/02-missing-teeth-direct.mp3) | [回声](listen/studies/02-missing-teeth-returns.mp3) |
| III　Selvedge · 布边 | [30 秒](listen/03-selvedge.mp3) | [直达](listen/studies/03-selvedge-direct.mp3) | [回声](listen/studies/03-selvedge-returns.mp3) |

### 听的时候

* **I，0.72 秒。** 第一击在脚步启动前落下。切到回声轨，听这记短击如何拖出密集细齿。7 秒后，两个人开始沿栅走，敲法暂时维持原样。
* **II，8.76 秒。** 缺口两边的木条都能回声。两人停步，六击缩成三击。先播放直达轨记住落点，再以同一音量播放回声轨，低沉脚跟与细碎木响的比重发生变化。
* **III，13.43 秒。** 木条间隔从西边的 52 厘米换成东边的 23.5 厘米。折返后，五击按倒序重现。最后四声间的留白越来越长。

### 重放与修改

试听版为 48 kHz、双声道、160 kb/s MP3。再生无损 16 位 PCM 需要 Python 3 和 NumPy。导出 MP3 另需带 libmp3lame 的 FFmpeg。绘谱另需 Matplotlib。以下命令从本目录运行，输出目录使用新名称。

```sh
python render.py --out my-wav-edition
python render.py --score score/02-missing-teeth.json --format mp3 --out my-second-movement
python make_score.py --score score/01-comb.json --out my-comb-map.pdf
python -m unittest -v test_fence
python check_audio.py
```

复制其中一个 JSON，改变一项再导出。例如将第二乐章第二排起点从 3 米改为 5 米，缺口东侧会退出两米，原有敲击与路线仍能逐拍比对。

| JSON 字段 | 排列与单位 |
|---|---|
| `rows` | 每排木条的起点 x、起点 y、沿 x 间距（米）、数量 |
| `path` | 秒、敲击者 x/y、听者中心 x/y。两节点间直线匀速行走；相同坐标表示停步 |
| `hits` | 秒、音色、力度（大于 0 至 1）。heel 为下滑低频脚跟，knuckle 为带短暂木质共鸣的脉冲，pin 为尖点，husk 为四束摩擦声 |
| `duration`、`guide` | 总秒数以及印谱用的时间与动作提示。每条路径覆盖整个乐章。结尾需留出最远回程与音色尾音 |
| `slug`、`title`、`subtitle` | 文件名、乐章名、副题 |

### 声音模型

敲击时取两人当时的位置。两耳沿 x 轴相隔 18 厘米，始终面向同一方向。每条回声的延时为“声源至木条距离 + 木条至耳距离”除以 343 m/s。相邻回声有时密到足以形成一个音高。相干叠加保留了不同路径之间的干涉。两条腿长度分别为 a、b 米，回声相对权重为 0.65/√((1+a)(1+b))；每种敲击再施加发送量。直达路径长 d 米时权重为 0.65/(1+d)。每次到达分配至相邻两个采样点。

这是一架在二维平面上作曲的虚构乐器。耳廓滤波、遮挡、空气吸收、连续多普勒与多次反弹均超出模型。每个乐章的三个轨共享母带增益；在生成的 PCM 中，直达与回声重加的误差最多为一个整数幅度单位。MP3 单独压缩后请用作听感对照。

[创作设计及三项研究来源](DESIGN.md) · [制作轮次与验证记录](HISTORY.md) · [可编辑的三首输入谱](score/)

### 把同一击移到门的另一边

播放 [四秒对听 WAV](listen/gate-audition/pair.wav)。第 0、1 秒是第二乐章第一记 heel 在原位和路线第 16 秒位置的完整声音。第 2、3 秒只听这两个位置的围栏回声。四次共用一次敲击的音色、力度与母带增益。原位置左耳第一道回声到达于 11.42 ms，换位置后是 16.62 ms。[分段和双耳路径时刻](listen/gate-audition/timing.json)

`python audition.py score/02-missing-teeth.json 1 16 my-pair` 可生成自己的 WAV 与时刻表。第二个参数按谱中次序从 1 开始数，第三个参数选择同一乐章内任意秒的走位。每组留出足够的回声尾音再播放下一组。

### 自制谱中的密集路线与长提示

每个乐章有独立页码。节点较少时，可从主谱右侧的小表读出走位。节点数超过六个或数字较宽时，主谱列出坐标表所在页，附页逐行给出时刻、敲击者与听者的平面位置。超过三行的动作提示也有专用提示页；换页时会重印当下的时刻并标记 *continued*。地图根据木条及两人路线取景，可使用负坐标或高于 5 米的纵坐标。

绘制中文谱可安装 Noto Sans CJK。使用 CFF 轮廓的该字体时，还需 Poppler 的 `pdftocairo`，用于把可选择的中文文字嵌入 PDF。印谱回归测试使用 Poppler 的 `pdftotext`，运行 `python -m unittest -v test_score`。

## 独立验收与本批展示

[已审源码、发现与复验](REVIEW.md) · [批次交付记录](../_lab/batches/20261202-d79ca99cb0/DELIVERY.md) · [作品展览](../_lab/batches/20261202-d79ca99cb0/index.html)
