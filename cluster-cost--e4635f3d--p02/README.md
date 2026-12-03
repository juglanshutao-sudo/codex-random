# 临界簇的代价

一个为统计物理仿真者准备的二维 Ising 采样成本实验。输入算力预算、格点尺寸、温度和观测量，读取预期有效样本数与均值标准误。周期正方晶格取铁磁耦合 J=1、kB=1、零外场。能量 E/N 按每自旋报告，|m| 是总磁化绝对值除以格点数。研究只把 E/N 与 |m| 当作观测量。

![四个格点尺度的邻边检查效率、临界点的分块相关性和实测轨迹](evidence/results/efficiency.png)

**L=24 临界点**，生产阶段每百万个近邻槽位，Wolff 的 |m| 估计得到约 184 个有效样本，随机单点 Metropolis 约 7.5 个。预先指定的效率比为 **24.57（逐格近似 95% 区间 19.00–31.78）**。T=4.5 同格点的能量效率比为 1.79（1.40–2.30）。以下用“检查”指访问一个相邻自旋。团簇翻转与局部提议的随机数、栈队列和内存操作各有不同，同一台机器上的 CPU 时间另外列出。

## 直接试算

只需 Python 3.10+，随附正式数据和已算出的表。

```sh
python budget.py --size 24 --temperature tc --observable abs_m --budget 1000000
python budget.py --size 16 --temperature 4.5 --observable energy --budget 3000000 --target-se .005 --include-warmup
```

输出列给出一次预热的平均检查数、用于生产的检查数、有效样本数、预期 MCSE 和达到目标标准误需要的检查数。默认预算全部用于生产；加上最后一个选项可核算新开一条链。如果预算没有覆盖预热，ESS 显示零，MCSE 显示 n/a。两种温度、四种尺寸的完整结论在 [实测报告](evidence/results/report.md)，另有一份[命令行输出](evidence/budget-example.txt)。

## 复验与新实验

仿真需要系统 C99 编译器（默认 cc，可设置 CC），Python、NumPy。重算统计表及图另需 SciPy、Matplotlib。使用适当的 Python 环境安装后在本目录执行。

```sh
python -m pip install -r requirements.txt
python experiment.py check
python experiment.py exact --size 4 --temperature tc
python analyze.py evidence/study --out local-report
python experiment.py run --out my-study --sizes 8 16 --temperatures tc 4.5 --seeds 8 --warm 1024 --blocks 4096
python analyze.py my-study --out my-results
python budget.py --results my-results --size 8 --temperature tc --budget 5000000
```

正式网格的等价命令是 `python experiment.py run --out replay`。仿真拒绝覆盖已有目录；可选新的路径重跑。固定主种子、尺寸、温度、算法与重复编号决定每条独立随机流，整数矩和计数可以逐项重放，CPU 时间随硬件和系统负载而变。快速试用可选 `--sizes 4 --temperatures tc --seeds 4 --warm 128 --blocks 512`，这份短链输出仅供检查流程，小晶格统计校准有可能失败。依赖实测为 CPython 3.12.14、GCC 14.2.0、NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8，x86_64 Linux。

## 实验如何比较

- **可反驳假设。** 预先指定 L=24、临界温度 Tc=2/log(1+√2)、|m| 的 Wolff/Metropolis 单位检查效率。区间下界大于 1 记支持，上界小于或等于 1 记反证，跨 1 记证据不足。高温 4.5、其余尺度及能量均为对照。
- **相同物理模型。** 每个站点有四个有向近邻槽位，每条物理边对 E 计一次。随机单点提议用 min(1,exp(−ΔE/T)) 接受。Wolff 均匀选择种子，沿同向近邻以 1−exp(−2/T) 概率纳入，随后翻转整簇。Metropolis 每提议访问四邻居；Wolff 每扩展一个入簇站点访问四邻居，失败的边、已有成员和异向邻居都在检查数内。同步维护能量和磁化；自检用全场重算监测每次更新。
- **固定转移时钟。** 每次基本转移后都计入观测，包括 Metropolis 的拒绝。将固定次数的转移压成一个整数矩块。Metropolis 每块含 L² 次提议，Wolff 在 T<3 每块两团，在 T≥3 每块 max(2, floor(L²/8)) 团。块是存储单位，成本在结束后按真实检查累计。每个算法、尺寸、温度组合的八条链各有四次全正、四次随机初态。每链独立预热 1024 块，再记录 4096 块。
- **误差换算。** 令每个块有 s 次转移，把 b=128 个相邻块的均值组成一批。样本方差 V_batch 取自 32 批；σ² 由所有转移上的一、二阶矩计算。每有效样本所需检查数 C=b×V_batch×每块平均检查数/σ²。相关膨胀因子为 bs×V_batch/σ²，典型产率为 10⁶/C。按各算法独立链 log C 的均值取几何平均，端点用 Welch 自由度和 t 分位数求得。没有对其他温度或观测的多个区间做家族校正。每方法自己的边际方差用于目标精度换算。
- **交叉检查。** 独立的 NumPy 枚举直接把 65,536 个 L=4 自旋组态按 Boltzmann 权重加权。Tc 的 (E/N,|m|) 为 (−1.565623788,0.843860445)，T=4.5 为 (−0.526165815,0.373204553)。八项链均值与枚举差均在四个跨链标准误内，最大为 3.65。另列每组冷、热起点、传统 split-Rhat、固定块 ACF 与分块宽度/链长敏感性。
- **结论边界。** L=24 临界 |m| 在全链 b=32/64/128/256 时效率比分别为 10.56/16.96/24.57/27.38，主宽度的半链结果为 21.40。这个尺度下局域链的平均 |m| 为 0.7067±0.0056，团簇链为 0.6784±0.0012（跨链标准误）。较慢链的均值差异和未平坦的分块曲线使倍率仍有系统误差。预计的 ESS 与目标精度是渐近量，局域计数只有个位数 ESS 时可观察到明显的预测偏差。当前没有拟合热力学极限的动态指数。

## 证据与复用

| 文件 | 可以检查什么 |
| --- | --- |
| [manifest.json](evidence/study/manifest.json) 和 [blocks.npz](evidence/study/blocks.npz) | 每链种子、初态、步长、预热耗费和耗时。每个 chainNNN 数组的七行依次为 ΣE、ΣE²、Σ\|M\|、ΣM²、检查数、翻转数、随机字数；列是时间有序固定块。Wolff 的块翻转数/步长就是该块的平均簇大小。 |
| [chains.csv](evidence/results/chains.csv) 和 [chain_errors.csv](evidence/results/chain_errors.csv) | 每条链的工作耗费、平均簇大小（局部法为接受率）、随机数、观测量、批均值标准误、时间和翻转成本。计时是单进程生产段 CPU 秒，包含测量和二进制输出，排除编译和后处理。 |
| [cost.csv](evidence/results/cost.csv) / [ratios.csv](evidence/results/ratios.csv) | 预算换算、分块/原始方差、校准和八组合敏感性（前半与全长，块宽 32/64/128/256）。原始方差可从 chain_errors.csv 的 marginal_sd 还原。 |
| [acf.csv](evidence/results/acf.csv) | 跨种子平均的固定块均值相关曲线，含滞后零至 64。两算法块的工作量不同，图下半只解读相关形态。 |
| [kernel-check.txt](evidence/kernel-check.txt) / [轮次记录](ROUNDS.md) | 枚举基准、能量与计数审核、已完成的轮次及尚待解决的问题。 |

## 三个参照与本实验范围

1. Wolff 的原始研究提出从一个种子构造随机团簇和集体翻转，并考察长程观测量随尺寸变化的相关时间。这里沿用单簇机制、逐站记账，仅实测到 L=24 的两个标量观测。[Wolff 1989](https://doi.org/10.1103/PhysRevLett.62.361)
2. Budd 的课程从详细平衡推导加边概率，同时展示平均团簇体积与等效扫描的换算。这里把失败的邻边访问、翻转量和有限预算的计算分开记录；扩展到外场或其他自旋系统仍需重新推导更新核。[Cluster Algorithms](https://hef.ru.nl/~tbudd/mct/lectures/cluster_algorithms.html)
3. ALPS 的 MC-01a 可在通用多模型框架中比较局域与团簇的自相关、检查分箱误差随尺度变化。这个独立小实验加入逐种子整数矩、冷热起始和指定预算查询，没有 ALPS 的多模型与广尺度测试范围。[ALPS MC-01a](https://alps.comp-phys.org/tutorials/mcs/mc01a/)

批均值估计的理论背景见 [Flegal 与 Jones](https://doi.org/10.1214/09-AOS735)。本项目是 20261202-e4635f3d 批次 P02 的独立数值实验。研发、数值检验、图表与文稿来自项目负责人 /root/p02；批次协调与登记由 /root 承担。
