# 网格重排账本

当几何网格的节点被任意编号，花一次代价重排稀疏矩阵，要做多少次矩阵向量乘才能回本？本实验固定网格与算子，只改变编号，分别比较原序、稳定全局度排序和反向 Cuthill–McKee（RCM）。

六种打乱编号的二维、三维网格上，对五个种子的配对比值取中位数，RCM 的半带宽均低于原序的 9%，下轮廓均低于原序的 16%。拓扑相同也可能有不同结论。自然编号的 32×32 网格，原序和 RCM 的半带宽同为 32。17 点居中星图的半带宽从 8 升到 15，轮廓从 44 降到 16。[六组对照及完整坏例](evidence/results.md)

512×512 打乱网格的本次实测中，RCM 准备耗时 87.5 ms，七轮配对时差均为正，估计在第 112 次乘法收回成本。V1 在预热和每次计时调用中都复用同一个数值完全不变的向量，分配乘积后即丢弃；该计时并非迭代求解。改变 CPU、并发负载或每次都要还原向量，将改变回本次数。[原始逐轮计时](evidence/full/timings.csv)

## 向量每次都变化时

V3 按相同图、起始向量、准备费用，在同一运行中打乱六种“输入方式 × 排列”组合的顺序。每块执行八次乘法：fixed 每次使用原向量；chain 把前一次乘积送进下一次乘法，块末验证整条链等价于原坐标下的八次乘法。SciPy 每次分配乘积数组。该对照对应 [Asudeh 等的输入输出交换实验，§3.1](https://arxiv.org/html/2506.10356v2)。

| 512²，单进程，seed 11 | 原序中位数 | RCM 中位数 | 配对节省中位数 | 估计回本 |
|---|---:|---:|---:|---:|
| 固定数值 | 2.197 ms | 1.322 ms | 0.864 ms | 187 次 |
| 前次输出作为输入 | 2.283 ms | 1.292 ms | 0.947 ms | 171 次 |

两种工作负载的 RCM 都有 7/7 个块节省时间，度排序均为 4/7。V3 的一次 RCM 准备耗时 161.4 ms。历史 V1 的 112 次、同轮 V3 固定输入的 187 次、链式输入的 171 次都是单次准备和有限短块测量推算出的阈值。比较输入策略应使用 V3 内部对照；缺少机器间重复，也没有运行完整求解器。[原始块、汇总与运行配置](evidence/workload/)

## 本地复现

在此目录中使用 Python 3.12。已有 NumPy 和 SciPy 的环境可直接运行。每条输出命令需要新的目的目录。

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python mesh.py check
python mesh.py demo --save-orders --out my-demo
python mesh.py case --shape 8x128 --label shuffled --seed 23 --rounds 9 --save-orders --out my-strip
python mesh.py case --shape 257 --star --label natural --out my-star
python mesh.py full --out my-full
python report.py my-full
python -B test_report.py
python -B workload.py --side 512 --steps 8 --rounds 7 --seed 11 --out my-workloads
```

`--shape` 接受一至三维正整数，默认 32x32。星图用一维点数。固定 demo 同时演示随机编号网格与坏例。[示例输出与可重新打开的排列](evidence/demo/)

```python
import numpy as np
with np.load("my-demo/orders/32x32-grid-shuffled-11.npz") as f:
    print(f["rcm"][:12])  # 每个新位置对应输入 CSR 的旧行号
```

## 如何读账本

- `metrics.csv` 每个图、编号、种子、方法一行。半带宽是相邻顶点编号的最大距离。下轮廓逐行累计行号与最左非零列（含对角）的距离。空边集两项均为零。
- `timings.csv` 保存轮号、随机执行顺序、批内调用次数和总纳秒数。每轮每种方法先预热一次，再对同一输入循环。以相同轮号的原序减本方法得配对时差。如果全部轮次都节省时间，回本调用数取准备耗时除以配对时差中位数，再向上取整。空白表示此数据无法给出稳定的正收益估计。
- 准备计时包含排序、矩阵双轴切片、CSR 索引排序和输入向量重排。身份映射沿用已有对象，额外准备成本记零。所有方法使用双精度移位图拉普拉斯算子，逐例检验重排后的乘积。方法测量顺序可由种子重放。65 个案例只有自然编号的结构数据在换种子时重复；计时和输入向量仍独立生成。
- 结构结果针对已列明的图和 SciPy 实现。模型只计一次准备，没有测量冷启动、分解填充、并行求解或输入输出每次转置的场景。七个计时块的同号判据是探索性规则，无法据此给出跨机器置信区间。

## 来源与证据

[登记假设、参照阅读及验收阈值](docs/preregistered.md) · [轮次记录](docs/iterations.md) · [原始结构与准备耗时](evidence/full/metrics.csv) · [运行版本及参数](evidence/full/run.json) · [边界校验](evidence/check.txt) · [错误输入](evidence/invalid.txt)

合成网格、星图、测量代码和本次输出均为本项目自行生成。SciPy 和 NumPy 是 BSD-3-Clause 运行依赖，安装版本见 requirements.txt。本项目引用的 NetworkX 和 Boost 为算法和置换方向核对资料，未复制其实现或数据。

## 许可范围

本版本的原创源码未附单独的开源许可证。矩阵与计时数据由项目生成。第三方依赖的许可证见上文。

## 独立验收

复验源码为 `78e55c17e387`，项目树为 `a1f9a50e1e2b`。独立评审的运行条件、原始发现及关闭依据见[评审档案](../_lab/batches/20261201-deda2bae/reviews/P03/)。
