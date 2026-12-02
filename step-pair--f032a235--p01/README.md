# Step Pair · 交替步长的稳定带

两个单独使用时都有界的 Verlet 步长，可以使一个线性振子每两步放大约 2.03 倍。给定谐振频率和步长对，Step Pair 计算周期映射的谱半径，按同一步数和物理时长与平均恒步方案比较，再用独立的时间推进检查有限窗口里能看到什么。使用者可据此复查参数选择，或将下面的反例用于数值积分课程。

![左侧为解析增长率及带边，右侧为相同振子的交替、恒步和连续能量轨迹](results/stability.png)

## 分析一个步长对

在本目录运行。Python 3.10+，标准库即可分析和复现实验。角频率 ω 的单位为弧度/单位时间，h₁、h₂ 使用同一时间单位。默认初态 x=1、v=0。

```sh
python step_pair.py --omega 1 --h1 0.8 --h2 1.9 --cycles 32 --csv /tmp/step-pair.csv
```

```json
{
  "u": "4/5",
  "w": "19/10",
  "half_trace_exact": "-12599/10000",
  "class": "exponential",
  "spectral_radius": 2.026286332080629,
  "log_growth_per_cycle": 0.7062047246068743,
  "log_growth_per_time": 0.2615573054099534,
  "cycles": 32,
  "log_frobenius_observed": 22.6099745271359,
  "log_max_energy_ratio_at_end": 45.219949054271815
}
```

`class` 是该两步周期的渐近分类。单位周期增长率适用于增长特征方向，`log_frobenius_observed` 来自两个基初态构成的传播响应。一个周期跨越 h₁+h₂。谱半径为 1 时仍可能线性增长，例如 `--h1 8/5 --h2 9/10`。步长参数接收十进制、小整数分数和科学计数法，按输入字面值精确分类。要求 ω>0 且 0<ωhᵢ<2。√2 的符号等步特例见协议，输入十进制近似值会分析该有理近似。时间积分使用二进制双精度，极近带边时应参照精确半迹。

`--x0` 和 `--v0` 改变 CSV 的物理初态。`--cycles` 允许 1 到 1,000,000；默认 32。每种方案含初态及逐周期采样，`alternate` 与 `fixed_mean` 的物理采样时间和步数相同，`fixed_first` 与 `fixed_second` 各有自己的时间列。`continuous` 用解析旋转生成。导出列 `x_scaled,p_scaled,log_scale` 满足 (x,v/ω)=exp(log_scale)×(x_scaled,p_scaled)，`log_energy` 是物理能量的自然对数，可直接比较很长的增长轨迹；零初态能量对应 −∞。

## 复现实验

```sh
python evidence/v0/probe.py
python -m unittest -v
python run_study.py --out /tmp/step-pair-study
python gain_study.py --out /tmp/step-pair-gain --edge-data /tmp/step-pair-study/edge_windows.csv
diff -qr results/v3 /tmp/step-pair-gain
diff results/summary.json /tmp/step-pair-study/summary.json
# 可选，仅重绘图版需要 Matplotlib 和 NumPy
python plot_results.py --data /tmp/step-pair-study
```

实测 Linux x86_64、Python 3.12.14；主实验一次约 0.82 秒、峰值常驻内存 15 MiB。绘图使用 Matplotlib 3.10.8 和 NumPy 2.3.5。浮点末位可能因平台而异。[实验协议与三篇对照阅读](docs/protocol.md) · [阶段记录](docs/iterations.md)

## 观测与边界

结果标签为**在声明范围内获得支持（作者实验）**。1,521 个等距合成步长对中，1,235 对有界，282 对指数增长，4 对处在非平凡 Jordan 边界。远带的 1,426 对全部通过预置斜率分类，其中 242 个指数点的每周期增长率最大绝对误差为 5.83×10⁻¹⁶。主网格和两个离网格点单周期半迹、行列式的最大绝对误差分别为 7.22×10⁻¹⁶、6.66×10⁻¹⁶。512 与 256 个周期的 Jordan 见证范数比为 1.999968。[验收原始汇总](results/summary.json)

| 观察窗口（周期） | 分类正确 | 分类错误 | 未决 |
| ---: | ---: | ---: | ---: |
| 32 | 1,481 | 0 | 40 |
| 128 | 1,517 | 0 | 4 |
| 512 | 1,521 | 0 | 0 |

对协议另设的 **14 个带边压力点**，32、128、512 周期的（正确、错误、未决）依次为（3、8、3）、（6、4、4）、（9、4、1）。在 u=1.6、w=0.9±10⁻⁶ 时，512 周期的诊断将两点都标为线性，精确分类分别为有界（−）和指数（+）。离开网格，在 u=1.6、w=0.9±10⁻⁶ 时，两侧直到 8,192 周期才满足协议的可靠识别条件。精确边上的振幅可以长期呈线性，一次短测不足以把它和极近边界的指数增长区分开。结论适用于预定两步周期、单频线性振子及完整速度的 kick–drift–kick。该表不估计其他步长分布的正确率。[逐格原始量](results/grid.csv) · [两个离网格样本](results/off_grid.csv) · [带边全部窗口](results/edge_windows.csv) · [首次可靠周期](results/edge_first.csv)

## 指定终点的最坏能量

对同一个步长对，若允许选择任意非零初始方向，第 n 个完整周期的物理能量最多是初始能量的多少倍？CLI 的 `log_max_energy_ratio_at_end` 给出这个比值的自然对数。最大化仅对方向进行，较早时刻可能达到更高能量。以相同的 32 周期终点为例，失稳对 (0.8, 1.9) 的最坏 log 比为 45.21995，均值恒步 (1.35, 1.35) 为 0.34478。另一个例子是有界点 (1.6, 0.899999)，在 512 周期末仍有 log 比 12.07057，约 17.5 万倍。其达到上界的初始方向角为 1.15012 rad，对应 (x, v/ω) 与 (cos φ, sin φ) 成比例。[方向与单轨迹实测](results/v3/gain_angles.csv)

闭式用两步矩阵的迹及剪切分量计算；对照从两个基初态逐步推进，在终点从 Gram 矩阵提取最大奇异值。7,605 个主网格终点、168 个带边终点的最大对数绝对差分别为 1.45×10⁻¹¹ 以下和 2.03×10⁻⁸ 以下；逐条推进 12 个最坏方向的最大差为 1.49×10⁻¹¹。该测量针对周期端点和归一化物理能量，仅覆盖协议内的输入与窗口。[推导及预设误差界](docs/gain-protocol.md) · [主网格](results/v3/gain_grid.csv) · [压力网格](results/v3/gain_edges.csv) · [验收](results/v3/gain_summary.json)

## 源码及数据

- [精确理论路径](model.py) 与 [独立标量时间路径](timepath.py) 各自实现核心运算。[实验脚本](run_study.py) 在结果不满足预置验收时返回非零。
- [见证响应](results/witness_norms.csv) 包含标量交点、非平凡带边、交替失稳和均值恒步的基响应。[能量轨迹](results/witness_trajectories.csv) 给出图中的完整时间数据。
- 论文阅读范围、适用差距与原链接列于协议。实验、代码和图版为本项目原创，原始数据均由脚本确定性生成。代码及合成制品采用 [MIT 许可证](LICENSE)。
