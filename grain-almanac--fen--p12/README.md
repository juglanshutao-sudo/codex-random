# Grain Almanac · 颗粒声历

将自录的短声音拆成大量重叠的小片段，编排成一段可回放、可重做的立体声作品。附带的《雨尺》用四次合成的尺片敲击和一段摩擦声做成 11 秒的三段小品。先听素材，再听成品，第二段会从疏落的敲击转入右侧密集的声团。[原素材](samples/ruler.wav) · [试听成品 WAV](samples/edition-37/mix.wav) · [乐谱](samples/rain-ruler.json)

## 写自己的版本

需要 Python 3.11+，标准库即可。下面的命令从项目目录运行。每次输出使用一个新目录；其中的 mix.wav 可以直接在音频编辑器中打开，recipe.json 可随源文件归档。

```sh
python3 grain.py render samples/ruler.wav samples/rain-ruler.json /tmp/my-rain --seed 37
python3 grain.py replay samples/ruler.wav /tmp/my-rain/recipe.json /tmp/my-rain-replay
cmp /tmp/my-rain/mix.wav /tmp/my-rain-replay/mix.wav
```

从手机或录音机导出整数 PCM WAV，采样率 8–96 kHz，8/16/24/32 位，单声道或双声道。默认自动选择双声道素材的读取方式，实际采用的声道会写进配方。用自己的文件替换上面的 samples/ruler.wav。复制乐谱 JSON，改 sections 中的段落，再用 render 导出。源 WAV 可改名或搬家，replay 会校验整份输入文件和最终 WAV 的 SHA-256，并按字段核对采样率、声道选择与逐段帧数、粒数、峰值和左右均方根；乐谱已完整嵌入配方。已在 Linux CPython 3.12.14 验证逐字节重放。浮点数学库或运行时改变可能产生量化差异，校验会报告差异。

| 每段字段 | 如何编辑 |
|---|---|
| name, seconds | 段名和时长。各段顺次拼接，每段 0.02–120 秒。 |
| density, grain_ms | 每秒 0.1–200 粒，粒长 2–500 毫秒。加大两者会提高重叠度。 |
| scan, scatter | scan 的两个数从 0 到 1，分别给出首尾声源位置；粒中心随时间线性扫描。scatter 为在该位置左右随机散开的源长比例。逆序端点可向前段素材回扫。 |
| speed | 每个输出采样前进的源采样数，−4 至 4。1 为原速，0.5 降一个八度，负值倒读，0 将片段锁定在单一采样值。 |
| window | hann 的两端较圆滑，sine 的起音斜率较大，triangle 以线性幅度升降。 |
| pan, spread | 从 −1（左）到 1（右）的起止声像，spread 为随机左右摆动半径（0–2），最终声像限制在两端之间。 |
| gain, fade_ms | 0–1 段增益和起落音的毫秒数，例如 [30, 180]。在段边界截断的粒同时乘段包络。 |

要听出控制项的作用，用同一个 seed，先把第一段的 pan 设成 [−1,−1]（JSON 里写 ASCII 的 -1）且 spread 设成 0，再改成 [1,1]。两次源位置保持相同，成品的这段移到另一只耳机。接着提高 density，再改 seed，可以比较不同取样位置和声像分布。

## 从立体声录音里挑声音

在乐谱顶层与 title 同级的位置加入 `"source_channel": "side"`，即可只用 L−R 的差分声部合成。试着把同一双麦录音的 `mid`（两路平均）、`side`（两路差的一半）、`left`、`right` 各渲染一版，保持 seed 不变，比较中心声源与两侧空间声。单声道录音支持 auto、mid、left。

缺省的 `auto` 先测整段录音的左右能量。若两路平均后的 RMS 小于较响声道的四分之一，便使用较响的一路，两路一样响时用左路。这样能挽回左右接近反相造成的抵消；局部段落仍可能发生抵消，可以明确选一路。其余情况使用 mid。配方的 channel_used 记录最终选择。老版配方会采用原有的平均规则重放。

## 实现与边界

每个起音按密度换算到样本位置。粒中心和声像各消耗一个有种子的随机数；读指针可在极短的源上多次折返，采用线性插值。等功率正弦/余弦声像系数乘到加窗样本上。每帧的叠加值除以 max(1, 窗权总和)，避免高重叠削顶并保留单粒起落音。三段使用不同粒长、窗和扫描方向。配方中的每段峰值、左右均方根和颗粒数方便检查静音、偏声道和导出误差。输入与输出各限 600 万帧，每个乐谱限 2400 万个粒内采样；输出沿用源采样率，整数 16 位立体声。线性插值升调可能引入混叠。

- SuperCollider TGrains 的触发、中心位置、速度、Hann 窗与声像提供了逐粒控制的参照。这里的中心位置采用可编辑的归一化扫描，额外导出可重放的离线配方。[TGrains 官方文档](https://doc.sccode.org/Classes/TGrains.html)
- Csound partikkel 支持多源混合、逐粒参数和多路输出。这个工具聚焦一段采样和两个输出通道，声道能量可从导出配方检查。[Csound 参考手册](https://csound.com/docs/manual/partikkel.html)
- Ableton Granulator III 允许演奏者调制粒的位置、大小和形状。这类从单个样本发现新音色的工作流是本项目的需求依据。文本乐谱适合比对两次编辑，实时 MIDI/MPE 演奏需要专用宿主。[Granulator III 官方介绍](https://www.ableton.com/en/packs/granulator-iii/)

源码、乐谱与 samples/make_source.py 生成的素材均由本项目编写，无外部音频。运行 `python3 -B -m unittest -v` 验证 PCM 宽度、短源、声道隔离、不同种子、配方回放与失败清理。运行 `python3 -B evidence/phase_check.py` 生成实际反相 PCM，并核对四种读取方式的独立波形测量。负责人 Fen P12。[阶段证据](STAGES.md)

## 交付核对

已复验版本 `14a8400f3fa0`。可在本目录运行 `python3 grain.py render samples/ruler.wav samples/rain-ruler.json my-rain --seed 37`。[最终独立复验](../_lab/batches/20261201-fen-781d/reviews/P12-final.md) · [批次记录](../_lab/batches/20261201-fen-781d/report.md)
