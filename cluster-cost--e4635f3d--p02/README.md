# 临界簇的代价

一个为统计物理仿真者准备的二维 Ising 采样成本实验。输入算力预算、格点尺寸、温度和观测量，读取预期有效样本数与均值标准误。周期正方晶格取铁磁耦合 J=1、kB=1、零外场。能量 E/N 按每自旋报告，|m| 是总磁化绝对值除以格点数。研究只把 E/N 与 |m| 当作观测量。

**在 L=24 临界点估计平均绝对磁化，长链测得 Wolff 每百万次检查约产生 167 个有效样本，随机单点 Metropolis 约 2.59 个。** 同一预热后生产预算下，按主批宽 1024 算出的效率比为 64.63，跨种子近似 95% 区间为 52.23–79.98。批宽减半和加倍得到 55.04 与 60.45，均支持 Wolff 占优；点估计对慢局域链的相关误差仍然敏感。以绝对磁化均值标准误 0.01 为目标，两法需约 198 万和 1.32 亿次生产检查。新开一条链，还须另计本实验约 1870 万次检查的长预热。

![独立短链与长链的批宽敏感性、邻边检查产率](evidence/critical-sensitivity.png)

图中阴影代表每个批宽各自的跨种子区间，虚线是长链主批宽。每次检查指访问一个相邻自旋。团簇与局域更新有不同的随机数和内存开销，单进程 CPU 秒另列在数据中。[长链复验](evidence/long-results/report.md) · [四个尺寸、两种温度的完整网格](evidence/results/report.md) · [各温度的轨迹及相关曲线](evidence/results/efficiency.png)

## 直接试算

只需 Python 3.10+，随附正式数据和已算出的表。

```sh
python budget.py --size 24 --temperature tc --observable abs_m --budget 1000000
python budget.py --size 16 --temperature 4.5 --observable energy --budget 3000000 --target-se .005 --include-warmup
```

输出列给出一次预热的平均检查数、用于生产的检查数、有效样本数、预期 MCSE 和达到目标标准误需要的检查数。默认预算全部用于生产；加上最后一个选项可核算新开一条链。如果预算没有覆盖预热，ESS 显示零，MCSE 显示 n/a。L=24 临界点默认读取独立长链，其余条件读取完整网格。每次试算同时显示批宽减半、主值、加倍的可用范围；用 `--results evidence/results` 可复查初轮预算。[命令行输出](evidence/budget-example.txt)

## 复验与新实验

仿真需要系统 C99 编译器（默认 cc，可设置 CC），Python、NumPy。重算统计表及图另需 SciPy、Matplotlib。使用适当的 Python 环境安装后在本目录执行。

```sh
python -m pip install -r requirements.txt
python experiment.py check
python validate_analysis.py
python experiment.py exact --size 4 --temperature tc
python analyze.py evidence/study --out local-report
python experiment.py run --out my-study --sizes 8 16 --temperatures tc 4.5 --seeds 8 --warm 1024 --blocks 4096
python analyze.py my-study --out my-results
python budget.py --results my-results --size 8 --temperature tc --budget 5000000
```

复验临界点的独立延长实验、重画批宽比较图：

```sh
python experiment.py run --out long-replay --sizes 24 --temperatures tc --seeds 12 --warm 8192 --blocks 32768 --seed 746419
python analyze.py long-replay --out long-report
python critical.py local-report long-report --out critical-sensitivity.png
```

正式网格的等价命令是 `python experiment.py run --out replay`。仿真拒绝覆盖已有目录；可选新的路径重跑。固定主种子、尺寸、温度、算法与重复编号决定每条独立随机流，整数矩和计数可以逐项重放，CPU 时间随硬件和系统负载而变。快速试用可选 `--sizes 4 --temperatures tc --seeds 4 --warm 128 --blocks 512`，这份短链输出仅供检查流程，小晶格统计校准有可能失败。依赖实测为 CPython 3.12.14、GCC 14.2.0、NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8，x86_64 Linux。

## 实验如何比较

- **可反驳假设。** 预先指定 L=24、临界温度 Tc=2/log(1+√2)、|m| 的 Wolff/Metropolis 单位检查效率。区间下界大于 1 记支持，上界小于或等于 1 记反证，跨 1 记证据不足。高温 4.5、其余尺度及能量均为对照。
- **相同物理模型。** 每个站点有四个有向近邻槽位，每条物理边对 E 计一次。随机单点提议用 min(1,exp(−ΔE/T)) 接受。Wolff 均匀选择种子，沿同向近邻以 1−exp(−2/T) 概率纳入，随后翻转整簇。Metropolis 每提议访问四邻居；Wolff 每扩展一个入簇站点访问四邻居，失败的边、已有成员和异向邻居都在检查数内。同步维护能量和磁化；自检用全场重算监测每次更新。
- **固定转移时钟。** 每次基本转移后都计入观测，包括 Metropolis 的拒绝。将固定次数的转移压成一个整数矩块。Metropolis 每块含 L² 次提议，Wolff 在 T<3 每块两团，在 T≥3 每块 max(2, floor(L²/8)) 团。块是存储单位，成本在结束后按真实检查累计。每个算法、尺寸、温度组合的八条链各有四次全正、四次随机初态。每链独立预热 1024 块，再记录 4096 块。
- **误差换算。** 令每个块有 s 次转移，把 b 个相邻块的均值组成一批。从 32 至 4096 的二次幂中选择能保留至少 32 个完整批的最大 b，短输入可用最小合格宽度。校准网格 b=128，独立长链 b=1024，均有 32 批；敏感性只保留可整分且至少八批的宽度。样本方差 V_batch 来自这些批的均值；σ² 由所有转移上的一、二阶矩计算。每有效样本所需检查数 C=b×V_batch×每块平均检查数/σ²。相关膨胀因子为 bs×V_batch/σ²，典型产率为 10⁶/C。按各算法独立链 log C 的均值取几何平均，端点用 Welch 自由度和 t 分位数求得。没有对其他温度或观测的多个区间做家族校正。每方法自己的边际方差用于目标精度换算。
- **交叉检查。** 独立的 NumPy 枚举直接把 65,536 个 L=4 自旋组态按 Boltzmann 权重加权。Tc 的 (E/N,|m|) 为 (−1.565623788,0.843860445)，T=4.5 为 (−0.526165815,0.373204553)。八项链均值与枚举差均在四个跨链标准误内，最大为 3.65。另列每组冷、热起点、传统 split-Rhat、固定块 ACF 与分块宽度/链长敏感性。
- **独立延长。** 初轮 4096 块的 L=24 临界 |m| 均值相差约五个合并跨链标准误（局域 0.7067±0.0056，团簇 0.6784±0.0012）。初轮主批宽 128 给出 24.57 倍。第二轮更换所有随机种子，每算法六次全正、六次随机初态，预热 8192 块、生产 32768 块。局域 0.67416±0.00425，团簇 0.67769±0.00063，相差 0.82 个合并标准误。采用同一批宽 128 时长链效率比为 31.58；增加到 512、1024、2048、4096 时分别为 55.04、64.63、60.45、51.18。最后一档每条只有八批。主批宽的前半链与全长估计分别为 74.62 和 64.63。
- **预算的解释。** 每百万检查的长链 |m| 预测在相邻三个批宽下为局域 2.59–2.99 ESS、Wolff 163.79–167.09 ESS。小预算只含个位数有效样本时，单次运行的误差会比大样本换算更难预测。95% 区间按固定批宽计算，批宽选择、初态和有限尺寸仍会影响推断。高温 T=4.5、L=24 的能量效率比仅 1.79（1.40–2.30）。实验未拟合热力学极限动态指数。

## 证据与复用

| 文件 | 可以检查什么 |
| --- | --- |
| [manifest.json](evidence/study/manifest.json) 和 [blocks.npz](evidence/study/blocks.npz) | 每链种子、初态、步长、预热耗费和耗时。每个 chainNNN 数组的七行依次为 ΣE、ΣE²、Σ\|M\|、ΣM²、检查数、翻转数、随机字数；列是时间有序固定块。Wolff 的块翻转数/步长就是该块的平均簇大小。 |
| [chains.csv](evidence/results/chains.csv) 和 [chain_errors.csv](evidence/results/chain_errors.csv) | 每条链的工作耗费、平均簇大小（局部法为接受率）、随机数、观测量、批均值标准误、时间和翻转成本。计时是单进程生产段 CPU 秒，包含测量和二进制输出，排除编译和后处理。 |
| [cost.csv](evidence/results/cost.csv) / [ratios.csv](evidence/results/ratios.csv) | 预算换算、观测均值、校准和多种批宽的前半链/全长敏感性。原始方差可从 chain_errors.csv 的 marginal_sd 还原。 |
| [长链原始整数矩](evidence/long-study/blocks.npz) / [种子与预热清单](evidence/long-study/manifest.json) / [长链的各批宽成本](evidence/long-results/scales.csv) | 单一临界条件的 24 条独立链，用相邻批宽复核预算。 |
| [acf.csv](evidence/results/acf.csv) | 跨种子平均的固定块均值相关曲线，含滞后零至 64。两算法块的工作量不同，图下半只解读相关形态。 |
| [kernel-check.txt](evidence/kernel-check.txt) / [轮次记录](ROUNDS.md) | 枚举基准、能量与计数审核、已完成的轮次及尚待解决的问题。 |

## 三个参照与本实验范围

1. Wolff 的原始研究提出从一个种子构造随机团簇和集体翻转，并考察长程观测量随尺寸变化的相关时间。这里沿用单簇机制、逐站记账，仅实测到 L=24 的两个标量观测。[Wolff 1989](https://doi.org/10.1103/PhysRevLett.62.361)
2. Budd 的课程从详细平衡推导加边概率，同时展示平均团簇体积与等效扫描的换算。这里把失败的邻边访问、翻转量和有限预算的计算分开记录；扩展到外场或其他自旋系统仍需重新推导更新核。[Cluster Algorithms](https://hef.ru.nl/~tbudd/mct/lectures/cluster_algorithms.html)
3. ALPS 的 MC-01a 可在通用多模型框架中比较局域与团簇的自相关、检查分箱误差随尺度变化。这个独立小实验加入逐种子整数矩、冷热起始和指定预算查询，没有 ALPS 的多模型与广尺度测试范围。[ALPS MC-01a](https://alps.comp-phys.org/tutorials/mcs/mc01a/)

批均值估计的理论背景见 [Flegal 与 Jones](https://doi.org/10.1214/09-AOS735)。本项目是 20261202-e4635f3d 批次 P02 的独立数值实验。研发、数值检验、图表与文稿来自项目负责人 /root/p02；批次协调与登记由 /root 承担。三位独立评审复现了数值布尔值造成的校准误报、短链分块边界和临界倍率敏感性，推动 V2/V3 修订。
