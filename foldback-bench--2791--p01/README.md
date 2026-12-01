# Foldback Bench · 折返音台

一个可复现的音频降采样实验。把 48 kHz 的双音送入 16 kHz 输出，440 Hz 本应保留，13 kHz 本应滤掉。直接做两点插值时，后者变成了 3 kHz 的哨音。换用 32 半宽的带限核，哨音消退。以下片段均为 2 秒、同一固定增益的单声道 PCM，点击后可下载试听。

| 场景 | 原始输入 | 两点线性 | 短核 | 长核 |
|---|---|---|---|---|
| 440 Hz 与 13 kHz，两种输出都应保住低音 | [48 kHz](results/two-tone-source.wav) | [3 kHz 伪音](results/two-tone-linear.wav) | [8 半宽](results/two-tone-short.wav) | [32 半宽](results/two-tone-long.wav) |
| 1.8→15 kHz 扫频，约 0.94 s 穿过 8 kHz | [48 kHz](results/sweep-source.wav) | [听反向滑音](results/sweep-linear.wav) | [8 半宽](results/sweep-short.wav) | [32 半宽](results/sweep-long.wav) |

![三组转换比下，线性、短核与长核在不同输入频率的总输出电平](results/response.png)

图中 1 为目标奈奎斯特频率。标记为实际测点，连线仅帮助沿频率阅读。非整比的曲线同时计入副带总能量。图示初相为 0.19 rad，另一初相见原始数据。

## 复现

在本目录用 Python 3.12，创建虚拟环境后运行。数值计算使用 NumPy，绘图使用 Matplotlib，回归测试还用 SciPy 单独实现的多相滤波作参照。

```bash
python -m pip install -r requirements.txt
python -B -m unittest -v
python -B bench.py probe --source 48000 --target 16000 --hz 13000
python -B bench.py run --out reproduced
python -B verify.py reproduced
```

`probe` 输出每个方法的预测折返频率、投影幅度与总能量。任一预登记数值门槛失败时，`run` 写出反例并返回 1。错误输入返回 2。输出目录下同名成果会被重新生成。只读主目录运行可设置 `MPLCONFIGDIR` 与 `XDG_CACHE_HOME` 指向可写缓存。

## 可复查的结果

3 个速率对（48→16、44.1→16、48→44.1 kHz）各覆盖 3 个通带点、2 个过渡带点、3 个阻带点、2 个初相和 3 个方法，共 144 个读数。所有测量都使用 200 ms 核心段、按 5 Hz 取整的音调及滤波器双侧解析延拓。长核在 18 个通带样本中最大主音增益绝对偏差为 **0.00323 dB 以内**，在 18 个阻带样本中，最小总 RMS 改善为 **62.40 dB**。[逐频原始记录](results/measurements.csv) · [门槛及反例计数](results/verdict.json)

以 48→16 kHz、0.19 rad 为例，表内单位为 dB，相对于输入单音 RMS。

| 输入 | 输出位置 | 线性 | 短核 | 长核 |
|---|---:|---:|---:|---:|
| 6.00 kHz | 6.00 kHz | 0.00 | −0.32 | −0.0032 |
| 7.84 kHz | 7.84 kHz | 0.00 | −12.47 | −46.74 |
| 10.50 kHz | 5.50 kHz | 0.00 | −56.79 | −93.45 |

**反例**：7.84 kHz 低于 8 kHz，仍受长核显著抑制。所选截止频率为目标奈奎斯特的 91%，较陡过渡带以损失边缘带宽换取阻带抑制。整比时线性取到原始样本，通带也测得约 0 dB，因此不能从本实验推断“所有频率下长核保幅都更好”。

## 读数与边界

- `tone_db` 用正弦与余弦最小二乘拟合预测输出频率，将恢复的峰值除以输入峰值 0.5。 `total_db` 将输出 RMS 除以理想输入 RMS，即 0.5/√2。两列均用 20 log10，比值底限为 10⁻¹⁵。
- 时钟使用约分后的整数格。两点线性与 Hann 截断 sinc 在同一输出时刻求值，长、短核的输入半径分别为 ceil(32 或 8 × 输入率 / 输出率)，逐相归一直流增益。普通输入边界补零，科学测量用解析防护片段排除起止瞬态。
- `probe` 支持 1–192 kHz 范围内的整数采样率、最高 16 倍降采样、最多 2048 个有理相位。源频率必须在 (0, 输入率/2) 内，恰好折叠到 DC 或输出奈奎斯特的音调存在相位退化，会返回错误。任意自定义频率可能与核心段不相干，极低频尤其会影响有限段 RMS。
- 数据为自生成合成信号。测量没有覆盖实时延迟、瞬态振铃、立体声、听觉阈值或商业转换器性能。WAV 只用于试听，定量实验采用浮点样本。起止瞬态与声卡重采样也可能影响实际播放。

[研究问题与三个一手参照](RESEARCH.md) · [迭代记录](ITERATIONS.md) · [回归测试输出](evidence/v1-tests.txt) · [试听文件机读验证](evidence/v1-artifacts.txt)
