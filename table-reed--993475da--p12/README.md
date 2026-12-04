# Table Reed · 谐波波表工作台

写下每个音色关键帧的谐波幅度和相位，把它们做成一组真正可循环的 WAV，再用固定音高从第一帧扫到最后一帧。示例 **Estuary reed** 从闷管音开始，经过双簧和铜管，最后留下高次泛音。试听文件为 4 秒、196 Hz、48 kHz 的单声道录音。[试听 WAV](examples/estuary-scan.wav) · [可编辑音色](examples/estuary.json) · [通用 PCM24 合并波表](examples/estuary-bank/packed.wav) · [Surge XT 专用 WAV](examples/Estuary-Surge-XT.wav)

![从示例 WAV 实测的周期波形与各帧谐波幅度](evidence/estuary.png)

## 做一份自己的波表

需要 Python 3.10+、NumPy 和 SciPy。本项目在 Linux x86-64、Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0 运行过。打开终端，进入本目录后执行以下命令。输出路径使用新名字，以保留先前的成果。

```sh
python -m pip install -r requirements.txt
cp examples/estuary.json my-reed.json
# 在文本编辑器中打开 my-reed.json，把 Split reed 的第 3 谐波幅度从 0.22 改成 0.40。
python table_reed.py build my-reed.json my-bank --frames 17
python table_reed.py audit my-bank
python table_reed.py scan my-bank my-scan.wav --hz 196 --seconds 4
```

用音频播放器打开 `my-scan.wav`。比较中音与高音区，可以再导出一次 `scan my-bank high.wav --hz 3200`。若只想试听双簧关键帧，添加 `--from .375 --to .375`。反向扫描用 `--from 1 --to 0`。完整参数见 `python table_reed.py scan --help`。

| 产物 | 用法 |
| --- | --- |
| `recipe.json` | 保存作者的关键帧。再次编辑后构建到新目录。 |
| `frames/000.wav` 等 | 每个文件恰好一个周期。导入接受单周期样本的振荡器。 |
| `packed.wav` | PCM24 单声道。所有帧首尾排列，每帧开头有一个 RIFF cue 标记。示例窗口长度为 1024。 |
| `spectrum.csv` | 对实际写出的 PCM 做傅里叶分析，列出峰值幅度 ≥ 1e−7 的谐波。相位以正弦为基准，单位为度。DC 与原表 Nyquist 项使用相位 ±90° 表示常数及余弦项的符号。 |
| `manifest.json` | 帧长、帧数、共同增益和文件摘要。运行 `audit` 会逐帧比较合并与单独文件，并以保存的关键帧重算样本。 |

### 音色文件

```json
{
  "format": "table-reed/1",
  "name": "Hollow pipe",
  "size": 1024,
  "keys": [
    {"at": 0, "name": "Closed", "partials": [[1, 0.45, 0], [3, 0.12, 30]]},
    {"at": 1, "name": "Open",   "partials": [[1, 0.45, 0], [5, 0.22, -20]]}
  ]
}
```

每组三元数依次为谐波序号、线性峰值幅度、正弦初相位（度）。位置 `at` 取 0 到 1，单关键帧的位置为 0。多关键帧按位置严格递增，并覆盖两端。谐波自然数范围为 1 至 `size/2 − 1`。可用 `dc` 和 `nyquist_cos` 保留外部 WAV 的直流和最高频余弦分量。支持 64 至 4096 个样本的二次幂帧长，最多 256 个关键帧或导出帧。

构建器在等距位置采样关键帧路径。省略 `--frames` 时，从关键帧数量开始依次尝试等距帧数，选择第一个让整条形变路径的最大单周期 RMS 误差低于目标的帧数。默认目标为 −72 dBFS，比较在公共增益和 PCM 量化前进行。可用 `--max-frames 32 --tolerance-db -84` 限制帧预算并收紧误差；预算耗尽时导出误差最小的候选，并在终端与 manifest 标明是否达标。旧版 bank 可直接重开。

在必须导出精确帧数的宿主上使用 `--frames N`。示例用 17 帧，把 0、0.375、0.75、1 精确放在 0、6、12、16 号帧。固定帧数也会报告最大误差；manifest 的 `fit.worst_key` 给出最受影响的关键帧索引（从 0 开始）。核心算法对各谐波的复系数作线性混合，所以相反相位的同幅分音可以在中点相消。所有帧共同使用一个增益，峰值超出 PCM 表示范围时共同衰减。周期末不重复首样本。

扫描器从实际 PCM 重建分音，并在整个录音中共用一个振荡相位。基频与谐波序号的乘积达到或高于播放采样率的一半时即剔除该分音。线性扫描会给载波增加调制边带，本工具所作的带限保证针对**载波**。扫描输出默认加 8 毫秒渐入渐出；测量静态频谱时可以使用 `--fade-ms 0`。

### 听清短暂的音色变化

[对比试听](examples/key-stop-comparison.wav) 使用同一份[五关键帧音色](examples/key-stop.json)和相同的扫描速度。开头 2 秒用五个物理帧，在 37.5% 处遗漏一次簧片爆音。静音 0.25 秒后，第二段用自动挑选的九帧保留这次变化。在 3.0 秒附近可听到第二段的爆音。

```sh
python table_reed.py build examples/key-stop.json accented --max-frames 16
python table_reed.py scan accented accent.wav --hz 196 --seconds 2 --rate 24000
```

该示例的 5 帧与 9 帧扫描相对原谱的误差分别为 0.09317 和 0.0000000371 FS RMS。此指标以固定基频、线性跨帧播放为条件。宿主若采用其他插值，结果会不同。[逐样本对照](evidence/v3-comparison.json)

### 导入并重开

```sh
python table_reed.py import-wave my-bank/packed.wav recovered.json
python table_reed.py build recovered.json reloaded
python table_reed.py audit reloaded
python table_reed.py import-wave my-bank/frames/000.wav single.json --size 1024
```

带有等距 cue 的合并文件可自动定帧，外部普通 WAV 需提供 `--size`。总样本数须为该值的整数倍。支持单声道整数 PCM 和浮点 WAV。导入周期可以为 8–16384 个样本，包含奇数和非二次幂；`--size` 填原文件每周期的样本数。使用 `--target-size` 指定目标振荡器的帧长。默认取不小于源帧长的最小可用二次幂，超过 4096 时取 4096。扩展帧长按周期傅里叶插值，缩短帧长会移除目标频带以上的谐波。终端给出的 `max omitted RMS` 是在原帧采样网格上，每帧因目标带宽及噪声门限舍弃的 RMS 中的最大值。

尝试把一个 157 样本的风琴周期转换为 2048 样本槽位。保留弱分量时，以独立周期 sinc 插值作参照，本例误差小于 0.5 个 PCM24 最低有效位。[原始单周期](examples/organ-157.wav) · [测量结果](evidence/v2-resize.json)

```sh
python table_reed.py import-wave examples/organ-157.wav organ.json --size 157 --target-size 2048 --floor-db -180
python table_reed.py build organ.json organ-bank
python table_reed.py scan organ-bank organ-A.wav --hz 220 --seconds 2
```

反变换默认丢弃弱于 −120 dBFS 的分量，可用 `--floor-db` 修改。导入生成每个物理帧的频谱关键帧，编辑原始稀疏设计则直接用 bank 中的 `recipe.json`。[示例回读文件](examples/recovered.json)

### 导出给 Surge XT

在项目目录运行下面的命令，从已有 bank 生成独立的 Surge WAV。第二个参数是新文件名。命令先核对 manifest、原始波表、单帧文件和配方，已有目标会报错。原示例也提供了可直接下载的成品。[Estuary-Surge-XT.wav](examples/Estuary-Surge-XT.wav)

```sh
python table_reed.py export-surge examples/estuary-bank Estuary.wav
```

在 Surge XT 中把一个振荡器设为 **Wavetable**，从波表菜单加载 `Estuary.wav`，按住一个音并调节 **Morph**。Estuary 的四个关键音色位于 0%、37.5%、75%、100%。其他宿主可依其要求选用原有的 PCM24 合并文件或单周期文件。[通用 bank](examples/estuary-bank/) · [Ableton 导入说明](https://help.ableton.com/hc/en-us/articles/360002719179-User-Wavetables)

专用文件直接读取 bank 已量化的 PCM24 样本，将每个有符号整数除以 2²³ 后写成单声道 IEEE Float32。每个值都可精确表示，保持原有次序、共同增益和 48 kHz 采样率。多帧复制原有 `cue ` 块，同时通过 `srge` 写入版本 1 和每帧样本数。对于单帧，专用文件仅用 `srge` 标记帧长，因为 Surge 优先读取 cue 间距，一个 cue 无法给出间距。通用 bank 的单帧 cue 仍保留。

| Estuary 输入 | 官方 1.3.4 与固定 nightly 的原生 WAV 读取结果 |
| --- | --- |
| 原始 PCM24 + 17 个 cue | 拒绝 24-bit PCM，未调用 `BuildWT` |
| 相同样本转为 Float32，仅保留原 cue | 拒绝该帧标记组合，未调用 `BuildWT` |
| Float32 + 原 cue + `srge=1024` | 一次调用交付 17 帧 × 1024 样本。全部 17,408 个值与逐帧原件相同，按波表模式传入且关闭补静音 |

原生读取器实测固定到 [1.3.4 的 f7b97c6](https://github.com/surge-synthesizer/surge/tree/f7b97c682ade0b87da85ca5968b63d5c7c98e68d) 和 [nightly 的 5bc43b6](https://github.com/surge-synthesizer/surge/tree/5bc43b6a4abaa4d132c71df3b7ea89b80777a14b)。独立的插件实测在 Linux 的 Pedalboard VST3 宿主中向两个官方插件发送 MIDI，并采集振荡器输出。两版的 17 个 Morph 位置均按频谱匹配到原帧 0–16；将帧顺序倒置后，均匹配到 16–0。可试听真实插件在四个关键位置的录音。[1.3.4 录音](evidence/surge-host/stable/stops.flac) · [nightly 录音](evidence/surge-host/nightly/stops.flac)

两种检查的命令、对照和适用范围分别记录在下列入口。[原生读取器复现](evidence/surge-native/README.md) · [VST3 渲染、测量与录音](evidence/surge-host/README.md) · [原有接口回归](evidence/surge-contract/README.md) · [R1 独立验收](reviews/FDEEP-993475DA-P12-R1.md)

### 验证与设计依据

```sh
python -m unittest -v
python evidence/v0_probe.py
python evidence/measure.py
python evidence/verify_resize.py
python evidence/compare_stops.py
ffplay -nodisp -autoexit examples/estuary-scan.wav
```

测量脚本需要 FFmpeg，最后一条命令需要 FFplay 与可用音频输出。此环境用 SDL dummy 完成了实时长播放链路。独立解析得到的合并数据与 17 个单独文件逐样本相同，导入重建误差为 1 个 PCM24 最低有效位。对示例录音的分析排除首尾 10 毫秒后，与原始音色独立计算结果的最大误差为 1.10 × 10⁻⁷。[数值证据](evidence/v1-measurements.json) · [16 项测试输出](evidence/v3-tests.txt) · [V1 独立验收](reviews/acceptance.md) · [阶段记录](evidence/stages.md) · [参照、用途与边界](SOURCES.md)

项目 20261201-993475da-P12，D 类创作工具。负责人为 `/root/p12`。

## 独立终验与交付

本批验收所用代码为 `fa0822486`。各项复核均保留原始发现及修正后的结论。[独立评审](reviews/README.md) · [批次报告](../_lab/batches/20261201-993475da/report.md)
