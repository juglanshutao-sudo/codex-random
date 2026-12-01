# Table Reed · 谐波波表工作台

写下每个音色关键帧的谐波幅度和相位，把它们做成一组真正可循环的 WAV，再用固定音高从第一帧扫到最后一帧。示例 **Estuary reed** 从闷管音开始，经过双簧和铜管，最后留下高次泛音。试听文件为 4 秒、196 Hz、48 kHz 的单声道录音。[试听 WAV](examples/estuary-scan.wav) · [可编辑音色](examples/estuary.json) · [可导入的合并波表](examples/estuary-bank/packed.wav)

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

构建器在等距位置采样关键帧路径。示例用 17 帧，把 0、0.375、0.75、1 精确放在 0、6、12、16 号帧。自行设置帧数时，应让希望精确保留的位置乘以 `帧数 − 1` 后为整数。核心算法对各谐波的复系数作线性混合，所以相反相位的同幅分音可以在中点相消。所有帧共同使用一个增益，峰值超出 PCM 表示范围时共同衰减。周期末不重复首样本。

扫描器从实际 PCM 重建分音，并在整个录音中共用一个振荡相位。基频与谐波序号的乘积达到或高于播放采样率的一半时即剔除该分音。线性扫描会给载波增加调制边带，本工具所作的带限保证针对**载波**。扫描输出默认加 8 毫秒渐入渐出；测量静态频谱时可以使用 `--fade-ms 0`。

### 导入并重开

```sh
python table_reed.py import-wave my-bank/packed.wav recovered.json
python table_reed.py build recovered.json reloaded
python table_reed.py audit reloaded
python table_reed.py import-wave my-bank/frames/000.wav single.json --size 1024
```

带有等距 cue 的合并文件可自动定帧，外部普通 WAV 需提供 `--size`。总样本数须为该值的整数倍。支持单声道整数 PCM 和浮点 WAV。反变换默认丢弃弱于 −120 dBFS 的分量，可用 `--floor-db` 修改。导入生成每个物理帧的频谱关键帧，编辑原始稀疏设计则直接用 bank 中的 `recipe.json`。[示例回读文件](examples/recovered.json)

在宿主中选择与产物相同的周期长度；加载合并文件可沿振荡器的位置参数扫描。Ableton 对预处理和 Raw 模式有专门说明，Surge XT 的手册列出了可识别的循环标记。本项目已验证第三方 FFmpeg 的 PCM 解码、cue 的独立字节结构和本工具的重开路径。原生 DAW 插件与实体合成器尚未实测。[Ableton 导入说明](https://help.ableton.com/hc/en-us/articles/360002719179-User-Wavetables) · [Surge XT 手册](https://surge-synthesizer.github.io/manual-xt/index.html)

### 验证与设计依据

```sh
python -m unittest -v
python evidence/v0_probe.py
python evidence/measure.py
ffplay -nodisp -autoexit examples/estuary-scan.wav
```

测量脚本需要 FFmpeg，最后一条命令需要 FFplay 与可用音频输出。此环境用 SDL dummy 完成了实时长播放链路。独立解析得到的合并数据与 17 个单独文件逐样本相同，导入重建误差为 1 个 PCM24 最低有效位。对示例录音的分析排除首尾 10 毫秒后，与原始音色独立计算结果的最大误差为 1.10 × 10⁻⁷。[数值证据](evidence/v1-measurements.json) · [测试输出](evidence/v1-tests.txt) · [阶段记录](evidence/stages.md) · [参照、用途与边界](SOURCES.md)

项目 20261201-993475da-P12，D 类创作工具。负责人为 `/root/p12`。
