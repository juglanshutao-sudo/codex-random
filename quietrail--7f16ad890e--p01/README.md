# QuietRail · 音频降位深的误差去了哪里？

给做 PCM 导出、量化器验证和数字音频教学的人。一阶误差反馈能压低低频误差，也会提高全带误差；足够安静时，一个固定直流输入甚至能驱动量化器产生窄带谱线。本实验在同一台模拟的 16 位量化器上独立切换抖动和反馈，交付 72 条完整输出序列及重算工具。

![QuietRail 两种输入的误差谱。左侧是安静正弦的误差密度，右侧是微小直流产生的 1500 Hz 谱线。](results/spectra.png)

左图在功率域对 8 个种子取平均，再对每 64 个频点求均值，绿色区域对应 20 Hz–4 kHz。右图保留原始频率分辨率，每点宽 2.9296875 Hz。无抖动反馈的误差在图示区间仅有一根非零谱线，用菱形表示。两图纵轴单位分别为每赫兹密度、单频点功率；假设检验始终用原始频点。

## 注册结果

在本实验指定范围内，H1–H4 获得支持。下表的 dB 变化先在各配对种子内按功率比换算，再报告中位数与完整极差。

| 输入与处理 | 实测结果 | 检验条件 |
|---|---:|---|
| 0.75 LSB 正弦，白 TPDF 加入反馈 | 20 Hz–4 kHz 误差 −10.34 dB [−10.67, −10.24]；全带 +3.05 dB [+2.93, +3.11] | 下降至少 6 dB，同时全带增加至少 2 dB |
| 1/32 LSB 直流，反馈量化加入 TPDF | 1500 Hz 单频点 −34.32 dB [−44.82, −28.38] | 下降至少 12 dB |
| 精确静音 | 直接舍入误差功率为 0；白 TPDF 均值 0.251297 LSB² | 与 0.25 LSB² 的偏差不超过 0.025 |
| 32766.875 LSB 稳态输入 | 白 TPDF 申请越轨的样本比例中位数 7.17%；反馈加 TPDF 为 28.34% | 供给信号在轨内，仍有样本请求越轨 |

近上轨条件下，所有方法输出峰值都是 32767 LSB，白 TPDF 和反馈加 TPDF 的请求最大值分别达到 32768 和 32769。以种子 100 为例，两者峰值绝对误差为 0.875 和 1.875 LSB。这解释了为什么仅检查输出文件的最大码值会漏掉被钳位的请求。原始计数、各输入的峰值、每种子的误差和全带结果见 [runs.csv](results/runs.csv) 与 [summary.json](results/summary.json)。

## 独立复现

需要 Python 3.12 和 NumPy。绘图另需 Matplotlib。测试环境为 Linux、CPython 3.12.14、NumPy 2.3.5、Matplotlib 3.10.8。命令在本目录执行。已有依赖时，模拟和绘图都可离线运行。

```sh
python -m pip install -r requirements.txt
python -m unittest -v
python quietrail.py run --out reproduced
python figure.py reproduced/codes.npz reproduced/spectra.png
python quietrail.py spectrum --archive reproduced/codes.npz --case idle_dc --method ef --out reproduced/idle-ef.csv
```

模拟通常耗时约一至数秒。运行会写入指定目录中的同名成果。导出的谱表有 8193 个频点，1500 Hz 的反馈基线功率为 0.001953125 LSB²。压缩归档 [codes.npz](results/codes.npz) 收录 4 路归一到目标 LSB 的 float64 激励及 72 路 int16 实际输出。键名形如 `quiet_sine__ef_tpdf__100`，确定性通道种子位置用 `fixed`。读者可用独立 FFT、时域计算或波形检查重算任一结论。

## 方法和可反驳性

[试验前协议](PROTOCOL.md) 冻结了输入、种子、阈值、反例和反馈递推。采样率 48 kHz，单条 16,384 个样本，正弦在整数 337 号频点（987.3046875 Hz）。四组分别为直接舍入、白 TPDF、仅一阶反馈、反馈加 TPDF。每个输入上，两组抖动方法共用 100 至 107 号 PCG64 各自的差分双均匀噪声。不同输入也复用同一组噪声，所以输入间结果有关联。无抖动组对每个输入仅跑一次。总误差取实际输出减输入，保留所有基频、谐波、DC 和 Nyquist。频带指标仅累加中心频率落入指定带内的频点。

反馈量化取 u=x+r，实际码 y=clip(floor(u+d+0.5))，下一残差 r=u−y。反馈关闭时 r 恒为 0。未钳位的适当 TPDF 使残差呈白噪声功率谱，一阶差分的功率倍率为 4 sin²(πf/Fs)。对注册频带的离散频点求均值得 −10.43 dB，全带理论代价约 +3.01 dB，与模拟接近。非抖动直流的另一个可手算结果是每 32 个样本输出一次 1，其中 31 个样本为 0。测试同时覆盖半格舍入、双轨溢出、抖动是否进入反馈、奇偶长度的谱归一化。

**范围。** 这是一项指定 4 个合成输入、固定采样率和输出字长的有限模拟。精确静音展示直接舍入零误差，近轨直流展示钳位时白噪声理论的条件失效。8 个种子的极差仅描述所观测波动。没有试听、模拟 DAC、音乐语料、重采样、高阶整形或不同采样率的实验。固定频带的电气功率无法回答可闻性。

## 参照与研发记录

| 实际查看 | 借鉴与本项目交付差距 |
|---|---|
| [Wannamaker 等，A Theory of Non-Subtractive Dither](https://www.robertwannamaker.com/writings/ieee.pdf)，§3.3 与定理 5 | 以两 LSB 峰峰值三角抖动的二阶矩 Δ²/4 校准静音试验。本文只复现指定有限样本的量，未复现论文完整概率论分析。 |
| [AES 97th Convention, Paper 3920](https://aes.org/publications/elibrary/elibrary-page/?id=6312)，摘要及出版记录 | 明确区分减法、非减法、有无反馈与总误差代价。本工具固定非减法路径，通过同种子四组对照输出可审计的 PCM 码。 |
| [SoX 手册](https://manpages.debian.org/unstable/sox/sox.1.en.html)，dither、clipping、headroom 章节 | 参照其白 TPDF 和峰值裕量提醒，提供钳位前后的独立计量。本工具未重现 SoX 专有曲线或对 SoX 命令行输出做一致性认证。 |

项目目录 `quietrail--7f16ad890e--p01`，负责人为本批次 P01 项目代理。登记后研发阶段、作者验证、可复查证据见 [阶段记录](STAGES.md)。
