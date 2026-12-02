# Disparity Horizon · 视差测距的无界置信集

给定已校正双目相机的一次带噪视差，求正深度的 95% 置信集合。包括一个逐次测量 CLI，以及覆盖 6 个真实距离、量化相位和噪声错设的配对实验。在模拟数据中，视差仅为噪声标准差两倍时，常用的一阶近似覆盖 86.39%，反演集合覆盖 95.01%，后者约一半没有有限上界。[实验报告和结果图](REPORT.md)

## 三分钟开始

Python 3.10+，NumPy。绘图另需 Matplotlib，无需图像、GPU 或网络数据。请在此项目目录执行。

```bash
python -m pip install -r requirements.txt
python horizon.py --help
python horizon.py phase-envelope --steps 1.37 3.93
python horizon.py measure 1.5 --sigma 1 --focal 800 --baseline .12 --step .5
python -m unittest -v
python horizon.py study --out my-run
```

焦距、视差、σ、量化步长的单位均为像素。基线为 0.12 米时输出单位是米。这个例子普通反演给出 [27.746 m, ∞)，delta 给出 (0, 147.625 m]。结果含集合形状，JSON 空值配合 shape 表示无界端、空集或拒测。若已知舍入分辨率，用 step 得到含半步误差的 expanded 结果；step=0 时两种反演相同。[示例实际输出](evidence/measure.json)

```bash
python horizon.py study --trials 1024 --seeds 77 --out small-run
python probe.py
# 可选，使用已安装的 matplotlib
python plot_study.py evidence/full/counts.csv study.png
```

实验需要新的或空的输出目录。默认三个种子与完整样本量已写入协议。对同一 NumPy 版本重跑后可用 `diff -r evidence/full my-run` 比较；Python 或 NumPy 版本差异会记在 summary.json 中。

| 入口 | 用途 |
|---|---|
| [DESIGN.md](DESIGN.md)、[PROTOCOL.md](PROTOCOL.md) | 事前登记的问题、实际执行参数和独立时间戳的范围 |
| [PHASES.md](PHASES.md) | 全部连续相位的解析覆盖界、严格故障阈值和独立计算途径 |
| [REPORT.md](REPORT.md) | 主指标、对照、全失覆盖反例、实机适用边界 |
| [counts.csv](evidence/full/counts.csv) | 每种子 × 条件 × 方法的整数计数、解析概率和有限宽度分位数 |
| [paired.csv](evidence/full/paired.csv) | 反演与每个比较方法的四格配对计数 |
| [samples.csv](evidence/full/samples.csv) | 固定前 24 个潜在观测和深度端点，两组代表条件 |
| [summary.json](evidence/full/summary.json)、[迭代记录](ITERATIONS.md) | 主检验、环境与复现实录 |

CSV 的 `r,bias,sd,h` 均以推断时假设的 σ 归一化；`phase` 表示真值离其下方格点的距离占整步的比例，h=0 时忽略它。`issued` 为所有非空且未拒测结果（包含无界），`finite` 为其中有有限上界者，`conditional_hit_rate=hit/issued`。宽度除以真实深度，只在有限子样本上计算，缺失分位数留空。samples 的 `lower` 为零时为正深度域的开端点。

本目录源代码、原创报告及由本地种子生成的模拟数据采用 [MIT 许可证](LICENSE)。参考论文的内容和权利归各自作者所有。没有复制外部图像或数据。
