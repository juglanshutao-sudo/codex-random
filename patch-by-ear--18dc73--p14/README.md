# 听音还原旋钮 · Patch by Ear

声音设计师手中只有一段合成音时，可以先从一个接近的预设开始调整。本工具听取固定单声部锯齿音源的一枚音符，估计起音、释放和低通截止，并导出可改写的 JSON 与重合成 WAV。

**先试听** [原音 → 停顿 → 重构](demo/listen-A-then-B.wav)。这枚 G4 来自留出测试组，实际设置为 16.95 ms、134.63 ms、1432.61 Hz，估计为 16.74 ms、134.73 ms、1424.67 Hz。[原音](demo/target.wav) · [预设](demo/preset.json) · [独立重构](demo/reconstruction.wav)

## 使用

验证环境为 Python 3.12.14、NumPy 2.3.5。预训练权重已随项目提供。在本目录执行以下命令，输出目录和目标 WAV 取尚未使用的名字。

```sh
python -m pip install -r requirements.txt
export OPENBLAS_NUM_THREADS=1
python patch.py match demo/target.wav my-match
python patch.py render my-match/preset.json my-reconstruction.wav
```

在音频播放器里交替播放输入与重构。修改 `my-match/preset.json` 中的 `cutoff_hz` 为 400，运行 `python patch.py render my-match/preset.json darker.wav`，可听到高次谐波变弱。保留 `voice` 标识；音高、峰值与相位也可调整。

| 旋钮 | 有效范围 | 定义 |
|---|---:|---|
| attack_ms | 10–155 ms | 线性包络从零到峰值 |
| release_ms | 35–350 ms | 松键后线性衰减到零 |
| cutoff_hz | 240–2150 Hz | 四阶巴特沃斯幅频响应的 −3 dB 点 |
| midi | 48–72 的整数 | 十二平均律，A4 = 440 Hz |
| peak / phase_rad | (0,1] / 有限浮点数 | 音量峰值与振荡器初相位 |

**输入契约。** 单声道、12 kHz、PCM16、0.800 秒。按键在文件首样本，0.400 秒松键，尾部补零。支持固定频率、已调音的单音，音源见下节。对于其他机器的采样，可先下混、重采样、按实际触键位置裁切。不同松键时间、混响、移调弯音和音源都会改变结论。软件分开处理三种结果。

| 返回码 | 文件 | 用户动作 |
|---:|---|---|
| 0 | report.json、preset.json、reconstruction.wav | 试听并编辑 |
| 3 | report.json 内的 reasons 和可计算的诊断 | 检查单音、谐波及包络；读取具体原因 |
| 1 | 终端错误 | 检查输入格式、预设或输出路径 |

## 从声音到参数

一个带限锯齿振荡器保留前 12 个低于防混叠界限的谐波。每个分音乘以固定截止的四阶低通幅频响应，再施加线性起音、保持及释放。这个音源通过逐谐波缩放实现静态滤波；未模拟电路的相位响应。输入基频从持续段 FFT 峰值估计，使用相对谐波、10 ms 分窗 RMS，以及与 24 个相对截止频率谱形的相似度构成 142 维特征。三输出岭回归在对数参数空间训练，共 429 个系数（含截距）。

种子 183014 生成 660 个不同旋钮三元组，三个旋钮独立按对数均匀抽样。先将整组划入训练 420、校准 100、测试 140，再为每组生成两个不同的音高、峰值与初相位变体。所有输入都经过 PCM16 量化。校准集的重构残差第 97.5 百分位与二次谐波比第 1 百分位形成两道门限。残差是对原音和重构的单位范数短时幅度谱求欧氏距离，窗长 256、步长 128。门限是当前采样分布的经验值。[分组和随机变量](evidence/splits.csv)

## 留出结果

训练标签各维的中位数是常数基线。三个误差均为平均绝对误差，越小越好。280 个测试音中返回 277 个预设，覆盖率 98.93%。表中“全部”包含拒答前的候选值，供审查选择性偏差。

| 同一批测试音 | 起音 ms | 释放 ms | 截止 Hz |
|---|---:|---:|---:|
| 模型，全部 280 音 | 0.376 | 0.657 | 25.67 |
| 常数，全部 280 音 | 33.561 | 66.234 | 484.70 |
| 模型，返回的 277 音 | 0.378 | 0.655 | 22.59 |
| 常数，返回的 277 音 | 33.583 | 66.203 | 480.08 |

同一合成器的音色范围较窄，测试与训练使用相同的声音生成过程。真实硬件、话筒录音与第三方插件的精度尚待实测。试听示例按测试日志顺序取第一个通过的样本。[逐音真值与估计](evidence/held-out.csv) · [完整指标](evidence/metrics.json)

在 AMD EPYC 9V74、x86-64 Linux、OpenBLAS 单线程上，训练音合成与特征提取 0.850 秒，求解权重 0.0021 秒，校准 0.330 秒。实验进程峰值 RSS 91,604 KiB，权重与校准值 6,642 字节。280 次进程内热推理中位数 1.10 ms、P95 1.52 ms。单次冷启动 CLI（含解释器、文件读写）实测 100.2 ms。全流程在 CPU 运行，零外部模型调用。用时依赖硬件和负载。[计时与环境](evidence/metrics.json) · [CLI 复验记录](evidence/verification.txt)

## 何时应弃权

白噪声、双音、330 ms 超范围起音、静音、仅有基频的正弦都实际触发了拒答。对正弦使用 320 Hz 和 1900 Hz 两种截止，再配平音量，PCM16 每个样本都相同。此时即便有无损重合成也无法识别原截止。有限的反例只验证这些样本；任意远域录音的拒答率尚未测量。[反例诊断](evidence/counterexamples.json) · [不可辨识实验](evidence/identifiability.json) · [正弦样本](demo/ambiguous_sine.wav)

```sh
python patch.py match demo/ambiguous_sine.wav rejected
OPENBLAS_NUM_THREADS=1 python train.py
python verify.py
```

第一条演示拒答并返回 3。第二条重新生成权重、数据分组、证据和演示文件。第三条通过真实命令入口复验数据隔离、基线、拒答、可编辑预设的听音回路、错误输入和输出冲突。

## 来源与研发记录

Masuda 与 Saito 的研究记录了用户将目标音色映射到旋钮的困难，并比较了参数与听感目标。这里把演示、返回的旋钮值及重合成残差放在同一工作流中。[ISMIR 2021 论文](https://archives.ismir.net/ismir2021/paper/000053.pdf)

torchsynth 公开的渲染接口让合成音与对应潜在参数成对返回。这里将带标签的声音变体按相同原始旋钮分组保存；语料规模与音色复杂度的差距见研发记录。[torchsynth 项目](https://github.com/torchsynth/torchsynth)

Magenta DDSP 以基频、幅度和谐波分布控制谐波合成器。这里保留可编辑、可重新渲染的控制输出。音源与回归器均为本项目独立实现。[DDSP 项目](https://github.com/magenta/ddsp)

P14 负责人负责本项目。源文件分工为 `instrument.py` 合成与 PCM，`matcher.py` 特征与拒答，`train.py` 训练和实验，`patch.py` 用户入口。项目状态与审查入口见 [项目元数据](project.json) 和 [阶段记录](docs/development.md)。

### 背景噪声下的弃权

使用 `OPENBLAS_NUM_THREADS=1 python -B noise_study.py` 可对 48 组新预设运行配对压力试验。每组保持音符、控制参数、相位和噪声实现不变，只改变噪声幅度，量化至与实际入口相同的 PCM16。无噪声与 60 dB 时各接受 47/48，40 dB 接受 23/48，30、20 和 10 dB 均拒绝全部 48 个音。该结果限定于本实验的合成白噪声及现有校准门限。逐音文件含真实参数、拒答原因和接受样本的绝对误差。[288 条原始结果](evidence/noise-sweep.csv)

导出音频前会将有限相位归约至一个周期，避免在谐波乘法时溢出。可运行 `python verify.py` 重演极大相位、权重加载、重新渲染与编辑。[独立评审](docs/review.md) · [修正后回归](evidence/v2-check.txt)

## 交付与复验

[初评](docs/review.md) · [修正后的独立复验](docs/retest.md)
