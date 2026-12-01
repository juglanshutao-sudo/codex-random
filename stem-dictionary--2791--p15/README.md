# 分轨试音台

先听 3.3 秒的[留出合奏](examples/round/mix.wav)，再独听[簧管](evidence/v1/bench/round/reed.wav)、[木质拨弦](evidence/v1/bench/round/wood.wav)和[玻璃音](evidence/v1/bench/round/glass.wav)。三轨均由导出的模型从同一个单声道混音估计。可以载入 DAW 对齐播放，并与[合成真值](examples/round/truth)切换核听。全部演奏使用原创合成器生成。

## 训练自己的模型

在项目目录运行。验证环境为 CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0，离线运行无需 GPU 或模型服务。没有依赖时先安装 `python3 -m pip install -r requirements.txt`。下例使用随附音例，指定新的输出路径即可重复操作。

```sh
export OPENBLAS_NUM_THREADS=1
python3 stems.py train examples/train my-dictionary.npz
python3 stems.py inspect my-dictionary.npz
python3 stems.py separate my-dictionary.npz examples/round/mix.wav my-stems
```

已有模型可跳过训练，把命令的模型参数设为 [dictionary.npz](evidence/v1/bench/dictionary.npz)。自己的训练目录按 `训练集/乐器名/音例.wav` 组织，每段只录一种声部，建议覆盖合奏音高、起音与持续段。支持 2–8 种乐器，每类 1–16 条音例；标签允许 1–40 个字母、数字、下划线或连接号，首字符须为字母、数字或下划线。每条音例默认学两个基谱，`--rank 1..4` 可以调整。默认混音求解 60 次，`--iterations 1..500` 可以调整拟合程度。

WAV 必须为相同采样率的单声道 PCM 或 IEEE 浮点，8–96 kHz，每文件 1–1,500,000 个采样点，浮点输入限于有限的 ±1 满幅区间。训练音例应有足够的活动帧；全静音混音会正确产生静音分轨。每段输出为同长的 float32 WAV，以原增益导出，允许 DAW 保留浮点峰值。输出模型及分轨目录须为新路径。若输入是双声道、采样率不同，请先在音频编辑器中明确选择声道或下混、统一采样率。

## 对照听与读误差

| 留出条件 | 玻璃音 SNR | 簧管 SNR | 木质拨弦 SNR |
| --- | ---: | ---: | ---: |
| 新旋律 round | 15.61 dB | 10.26 dB | 4.68 dB |
| 同时起音 crossing | 11.21 dB | 10.78 dB | 5.01 dB |
| 整曲升三个半音 shifted | −0.41 dB | 2.61 dB | 2.39 dB |

round 的木质拨弦最容易串到簧管，比较[该轨估计](evidence/v1/bench/round/wood.wav)与[原轨](examples/round/truth/wood.wav)。升调后，玻璃音和簧管都弱于均分基线；其余音色也只做了一个合成器条件。详细的逐轨基线、RMSE、错轨能量和模糊反例见[原始评估](evidence/v1/bench/metrics.json)。这里的 SNR 为 10 log₁₀(真值能量 / 波形误差能量)，保留幅度和时间误差。

静态滤波基线只看各声部示范音在整段的平均频谱。在 round 中，它分别得到 7.16、7.26、1.90 dB；均分基线分别为 0.91、2.65、−0.39 dB。可逐一回听[同音色的两位演奏者输出](evidence/v1/bench/identical)，其中只有左侧有声，推断时两边各得一半幅度。波形求和准确仍会辨错身份，静音右轨实际收到输入能量的 25%。

## 导出文件

- `乐器名.wav` 保留混音相位，以声部的软掩膜提取时频成分。
- `report.json` 记录输入与模型 SHA-256、每轨峰值及 RMS、掩膜分配的谱能量、总体模糊比例、字典跨源最高余弦及各轨重叠相加的最大误差。[示例](evidence/v1/bench/round/report.json)
- `frames.csv` 给出帧中心秒数、谱能量、模糊能量比例、各源分配比例。模糊指能量所在的频点没有任何声部的掩膜超过 0.60。优先核听能量高且模糊占比大的帧。最后一个中心可落在右侧零填充中。谱能量按掩膜分配；时域分轨之间可能相关，因此各 WAV 的能量之和与此口径不同。
- `activations.npz` 内的 H 为“字典列 × 时间帧”，source_index 标出每列的声部。加载使用 `numpy.load(path, allow_pickle=False)`。模型内 W 为“257 个频点 × 字典列”，meta 含每个训练文件的哈希、帧数和拟合误差。

## 重现实验

```sh
sh verify.sh
```

脚本在临时目录重新生成音例、学习字典、导出所有 WAV，并与归档指标和波形对照。[实际验证输出](evidence/v1/verify.txt)记录运行结果。也可单独运行 `python3 evaluate.py examples NEW_OUTPUT`。按已知真值复跑三个合奏条件、三个独奏条件，以及完全相同字典的反例；分轨命令本身只读取模型与混音。输入哈希、种子、每个音符的时刻、音高、力度在[样本清单](examples/manifest.json)。训练为 15 个独立单音，测试为重新生成的演奏，熟悉音高的条件与训练共享乐器生成器。升调后部分音高仍在训练集合内。三个短乐段来自单一合成环境，结果不能外推到真实乐队。

[方法与需求参照](docs/design.md) · [迭代与剩余问题](docs/iterations.md) · [V0 完整数值](evidence/v0/static.json)。本项目音频、各乐段编排和生成器均为本批原创，仓库使用者可复制、修改和再分发这些示例音频（CC0 1.0）。示例不含第三方音源；论文和软件文档链接供核对。
