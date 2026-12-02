# DecayBench · 脉冲响应的尾噪会把混响估长多少？

<!-- batch-55f5-release -->
**V4 已验收。** 在 48 个中低信噪比配对样本中，中位相对绝对误差从 125.98% 降至 1.08%。[已复验源码 fb47670](https://github.com/juglanshutao-sudo/codex-random/tree/fb4767047e7c7da289e24f1ac28f72aa4473d872/decay-bench--55f5--p03) · [methods 审查](../_lab/batches/20261201-55f5acddbf/reviews/P03-methods.md) · [replica 审查](../_lab/batches/20261201-55f5acddbf/reviews/P03-replica.md) · [scholar 审查](../_lab/batches/20261201-55f5acddbf/reviews/P03-scholar.md) · [批次交付报告](../_lab/batches/20261201-55f5acddbf/report.md)
<!-- /batch-55f5-release -->

输入一段单通道或多通道房间脉冲响应，DecayBench 给出两种宽带 T20 估计、实际回归时间窗、拟合度和尾噪诊断。T20 单位为秒，表示用 −5 到 −25 dB 的能量变化外推 60 dB 所需的时间。它适合声学研究者复核处理脚本，也可用来演示为什么同一段录音会得到差异很大的数值。

**预注册实验结果**。48 个中低信噪比配对样本全部得到补偿估计。估计相对误差绝对值的中位数从 125.98% 降到 1.08%。65 dB 对照中两者接近，原始积分为 0.852%，补偿为 0.858%。结论限于本实验的指数衰减模型、录音长度、种子和判据。双斜率样例给出了 R² 高达 0.995 的单个数值，但房间模型有两个不同的系数，因此该值只描述所选时间窗。[实验摘要](evidence/v1/summary.json) · [噪声与边界案例](evidence/v1/adverse.csv)

## 运行

分析和实验使用 Python 3.10+ 标准库。重新绘图可选用 Matplotlib 3.10.8。在本目录执行下列命令，实测环境为 Linux 和 CPython 3.12.14。

```sh
python decay.py evidence/v1/example.wav
python decay.py recording.wav --channel 2
python study.py /tmp/decaybench-reproduction
python decay.py examples/voices-room1.wav --start 1.01 --end 1.50 --shape
python profile_study.py /tmp/decaybench-profiles
python -m unittest -v
```

输入须为已得到的脉冲响应，截取从直达声附近开始的单次响应，并保留后段本底噪声。支持 8、16、24、32 位线性整数 PCM WAV；声道编号从 1 开始。常见的 IEEE float WAV 可先转为整数 PCM；不自动滤频、求逆扫频或混合立体声。每次实际估计只读输入，JSON 输出可重定向到自己的文件。输入格式错误退出码为 2。合法输入缺少估计条件时仍完成分析，结果为 unavailable，理由在 reason 字段。

样本 WAV 由已知 0.7 s 模型量化而来。实测原始积分估计 2.7401 s，补偿估计 0.7196 s。两者共用 −5 和 −25 dB 的相对阈值，各自用本方法的初始积分能量归一化，再确定时间端点。该样例的原始拟合窗为 0.059375–0.779750 s，补偿拟合窗为 0.058375–0.291500 s。noise_db_re_peak_sample 是估计的噪声功率相对全文件峰值采样功率的分贝值。它与生成器的初始总体信噪比使用不同参照。intersection_s 是拟合信号功率与尾噪功率相交的时刻，endpoint_margin_db 表示回归低端离交点还有多少拟合衰减余量。[实际 WAV 输出](evidence/v1/wav-result.json)

## 方法和边界

基线保留全部能量，逐点反向累加平方采样；候选估计使用 10 ms 块，在末尾 1/8 的块均方中取中位数估噪。尾段两半的中位功率比大于 4 时拒绝。候选从最高能量块开始，在净信号高于噪声 8 dB 的连续块上回归，得到交点之前的去噪积分和之后的单指数余能。参与积分的单个去噪采样可以小于零。候选要求 T20 终点比交点提前至少 5 dB，该阈值为本研究的工程选择。输出 R² 描述所选窗的线性程度，不提供置信区间。

固定网格使用 3 个 RT × 3 个初始 SNR × 8 个种子。种子在条件间复用，适合配对比较，不能把 72 行看成独立录音。中低 SNR 合并中位数受两档 SNR 的等权重影响，应结合分层结果阅读。实验没有按输出好坏筛选样本，也不对双斜率强设参考真值。完整参考、假设、拒绝条件、机制和三份参照的差距见[研究设计](DESIGN.md)。[全部 72 行](evidence/v1/grid.csv) · [阶段证据](STAGES.md)

## 能量曲线的早晚斜率

`--shape` 在通过 T20 可用性检查后，分别拟合 0 至 −10 dB 和 −15 至 −25 dB 两段，对每段外推 60 dB 所需的秒数。late_over_early 等于晚段外推值除以早段外推值。≥1.5 提示晚段变慢，≤2/3 提示晚段变快。此经验阈值是在观察过 V1 双斜率后选定的探索性标记。原样例的补偿 T20 为 1.569 s，R² 为 0.995，早晚两段却分别给出 0.806 和 1.608 s。

![探索样例的晚段与早段估计比；灰区为没有触发标记的范围。](evidence/v3/shape-profiles.png)

图中每点对应一个种子，短线表示各条件中位数。另设的 48 行实验包含两个拐点、三种晚段系数和八个新种子。32 个系数发生改变的条件中，17 个被正确标记，15 个显示 similar。两个不变系数对照组共计 16 行，复用八个种子，全都显示 similar。当拐点靠近早段或晚段拟合窗之外时，曲线可能在两窗内看起来相近。选窗诊断不能恢复两个物理衰减常数。[全部估计](evidence/v3/shape-cases.csv) · [分组计数](evidence/v3/shape-summary.json)

## 有录音底噪的实际空间

仓库附录音是 SRI/Lab41 的 VOiCES Room 1 瞬态记录，采用 TorchAudio 分发的 8 kHz 文件。命令中的 `--start` 和 `--end` 取源文件秒数，按最近采样边界取整，包含起点并排除终点。拟合窗与交点以截取起点为零。三次裁剪共享相同起点 1.01 s。

| 源文件终点 | 原始 T20 | 补偿结果 |
| --- | ---: | --- |
| 1.30 s | 0.801 s | 曲线未达到完整拟合区间 |
| 1.50 s | 1.203 s | 低端到交点仅余 1.10 dB |
| 2.00 s | 3.690 s | 低端到交点仅余 1.42 dB |

增加录音尾部明显改变了原始积分值。缺少校准真值，三次裁剪都未满足补偿估计的可用条件。首次终点沿用 TorchAudio 的主脉冲片段，另两次用于检查尾长敏感性。[实测文件逐次输出](evidence/v3/measured-crops.json) · [音频署名、许可证与源链接](examples/ATTRIBUTION.md)

## 复现与来源

执行 study.py 会在指定目录写入或覆盖 grid.csv、adverse.csv、summary.json 和 example.wav。与 evidence/v1 下的同名文件比较可核对 V1。源码、测试、种子与人工合成 WAV 均由本批 P03 项目负责人原创。附带的 VOiCES 实测 WAV 遵循 CC BY 4.0。研究资料保留原作权利与链接。独立审查由批次负责人记录，作者不签发独立通过结论。

可选重绘命令为 `python plot_profiles.py /tmp/decaybench-profiles/shape-cases.csv /tmp/decaybench-profiles/shape-profiles.png`。独立 V1 审查覆盖已有研究、方法实现与反例复现，发现的两个边界错误和时间窗表述已在 V2 修正。[方法](../_lab/batches/20261201-55f5acddbf/reviews/P03-methods.md) · [反例](../_lab/batches/20261201-55f5acddbf/reviews/P03-replica.md) · [研究问题](../_lab/batches/20261201-55f5acddbf/reviews/P03-scholar.md)

V4 修复了独立复验发现的截断 WAV。读取时同时检查 RIFF 声明长度、每个顶层块及填充边界、data 声明字节数和 PCM 整帧长度。正常的可选块、奇数块填充和 POSIX 输入管道均有回归测试。[V4 测试结果](evidence/v4/tests.txt) · [实验再现](evidence/v4/reproduction.txt)

## 原创软件许可

下列 MIT 许可适用于本项目原创源码与配套软件文档。随附的实测录音使用其来源许可，详见[录音署名与许可](examples/ATTRIBUTION.md)。

```text
MIT License

Copyright (c) 2026 DecayBench contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
