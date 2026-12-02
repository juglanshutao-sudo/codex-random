# Spin Window · 有限伊辛环的热化窗口

从六个全正自旋开始，在 βJ=0.7 的热浴链上，平均单位能量经过 23 次单点提案就进入 0.05 误差带，有符号单位磁化需要 156 次，总变差需要 127 次。把初态改成正负交替，磁化从第零步就等于平衡值。这个实验用完整概率分布检验选取哪个读数会改变热化判断。

![三种初态或更新规则下，六自旋环的能量、磁化与分布偏差](evidence/readings.png)

## 运行

Python 3.10+，核心和测试仅需标准库。进入本目录运行。输出目录需是新路径。

```sh
python3 -B spin_window.py -L 6 --beta-j 0.7 --initial plus --steps 320 --out run-plus
python3 -B spin_window.py -L 4 --initial 1010 --steps 8 --all-states --out run-bits
python3 -B spin_window.py --study examples/study.json --out run-study
python3 -B analytic_check.py run-study > check.csv
python3 -B -m unittest -v
```

编辑 [实验网格](examples/study.json) 可改变环长、温度、初态、步数和阈值。支持 3 至 12 个自旋、0 ≤ βJ ≤ 10、0 至 10000 步。每步遍历 L·2ᴸ 条候选边，长环和高步数的组合会显著增加时间。单点全分布输出也随步数增长。确定实验无随机种子。可用 `python3 plot_study.py run-study new.png` 从原始数据重绘图，绘图额外使用 Matplotlib。

| 输出 | 使用方式 |
|---|---|
| [summary.csv](evidence/study/summary.csv) | 每个条件一行，查看能量、磁化、TV 的入带时间、排序和截尾。空时间对应 CLI 的 `>T`。 |
| [curves.csv.gz](evidence/study/curves.csv.gz) | 每步的原始期望、各偏差及概率漂移。能量是 E/(JL)，磁化是 ∑s/L。 |
| [states.csv.gz](evidence/study/states.csv.gz) | 每个末态的二进制构型（1 代表正）、传播概率和平衡概率。`--all-states` 增存所有时间片。 |
| [settings.json](evidence/study/settings.json) | 实际参数，可直接再传给 `--study`。 |
| [CLI 实录](evidence/cli.txt) | 打开即可查看 48 组设置的结果。 |

## 计算和读法

零外场铁磁环的能量为 E/J=−∑ᵢsᵢsᵢ₊₁，末项首尾闭合，每条键计一次。枚举全部构型，以 exp(−βE) 归一得到 π。每次以 1/L 均匀选一点，Metropolis 的翻转概率为 min(1,exp(−βΔE))，热浴按条件概率 1/(1+exp(βΔE)) 翻转。保留原自旋的概率进入对角元。两种核均花费一次选点预算，即使选点后原地不动。以二进制浮点迭代 pₜ₊₁=pₜP；这里“精确传播”指枚举整条分布，计算仍有舍入误差。

磁化平衡期望因整体反号对称为零，直接采用 |⟨m⟩ₜ|。能量偏差为 |⟨e⟩ₜ−⟨e⟩π|。TV 为 ½∑ₛ|pₜ(s)−π(s)|。时间列取最早的 t，使从 t 到指定终点 T 的每个观测都在带内；最后一步超带时右截尾。这衡量指定观测窗内的持续入带。单时间点、单条轨迹或所有初态的最坏混合时间是不同问题。两个可观测量取值都在 [−1,1]，使用相同的绝对容差；总变差是 [0,1] 内另一个尺度的对照。

### 阈值恰在数值边界时

βJ=0 时，按相对初态的 Hamming 距离分壳。相距 d 的每个构型有 d 个邻居在内壳、L−d 个邻居在外壳。Metropolis 每步有 L 种等概率选择，热浴增加 L 种原地选择。用整数递推各壳的每构型路径数，TV 和两个可观测量的阈值分类都用整数交叉相乘，等于阈值算入带。比较的阈值为输入转成 Python 浮点数后精确表示的值，原始曲线仍保留全状态浮点传播的观测值。五自旋 Metropolis 的 TV 在第 4 步恰到 1/2，而下一个略小的可表示阈值在 60 步内均超带。[临界测试实录](evidence/cutoff.txt)

βJ>0 时，若偏差与阈值的距离不超过 64·(L+1)·(t+1)·ulp(1)，对应原始 CSV 的 `*_band` 字段记作 `near`。这个保护带按步数和每个状态的求和项数增长，是二进制浮点误差的经验性筛查。取最近一次确定超带与可能超带的位置，摘要给出可能入带时间区间，例如 `uncertain[4,>T]`。区间交叠时排序为 `undetermined`。预设网格全部时间都可单值判定或截尾。

## 实验与反例

[预定假设及反驳条件](protocol.md) 指定主实验为全正初态、L=4/6/8、βJ=0.7/1.0、两个核，T=320，阈值 0.05。十二组均为能量先入带，入带时间为 4 至 42 步。七组观察到两项均入带，另外五组的磁化在终点仍超带。H1 **在声明范围内获得支持**。各格保留在完整汇总中，截尾格无法给出真实磁化入带时刻或精确倍数。全正初态本身就是最低能态，低温能量从较小的初始偏差出发，早入带也受这个起点影响。

* 扩展到正负交替初态，24 个偶数长度案例全部逆序。平移一个格点等价于全体反号，转移核保留这两个对称性，故平均有符号磁化恒为零。观察多个物理量可暴露这个盲点。
* βJ=0 时 Metropolis 必翻转，一步改变一次正自旋数的奇偶性，每一时刻只能占据平衡质量为 1/2 的其中一类，TV ≥ 1/2。全正六自旋的能量和磁化分别在第 3、8 步入带，TV 仍截尾。热浴在无限温每次对所选自旋重新等概率赋值，⟨m⟩ₜ=(1−1/L)ᵗ。解析检验和数据支持 H2。
* 完整网格含 48 条链、15,408 个初始或更新后读数。最大总质量漂移 1.66×10⁻¹⁴ 以内。无抽样误差条，阈值、初态、环长及观察窗直接限制结论。该小系统不能预测大型自旋系统的混合时间或材料的物理时间。

## 用低阶关联独立复核

[核查程序](analytic_check.py) 只读导出的 CSV。设 γ=tanh(2βJ)，热浴在选中 i 时有条件均值 γ(sᵢ₋₁+sᵢ₊₁)/2。对所有选点求平均就得到 ⟨m⟩ₜ=m₀[1−(1−γ)/L]ᵗ。六自旋 βJ=0.7 的全正初态在第 155、156 步的磁化分别为 0.050267 和 0.049306，解释了首例的阈值时间。

再令 Cᵣ=(1/L)∑ᵢ⟨sᵢsᵢ₊ᵣ⟩。每步选中两项之一的概率是 2/L，因此对 r=1,…,L−1 有 Cᵣ(t+1)=(1−2/L)Cᵣ(t)+(γ/L)[Cᵣ₋₁(t)+Cᵣ₊₁(t)]，边界 C₀=C_L=1，单位能量等于 −C₁。这个 O(L) 的一步递推独立于全状态转移矩阵。平衡能量另由周期转移矩阵的两个特征值得到 −(u+uᴸ⁻¹)/(1+uᴸ)，其中 u=tanh(βJ)。

主实验的 7,704 个热浴时间点，能量递推与全状态输出最多相差 4.11×10⁻¹⁵，磁化闭式最多相差 2.48×10⁻¹⁵；48 组平衡能量最大差为 2.23×10⁻¹⁶。另用奇数环 L=5、βJ=0.45、初态 10110、T=63 检查无平移对称的初态。复核程序也会拒绝遗失条件、遗漏步和超过 10⁻¹⁰ 的绝对误差。[逐条件核查](evidence/analytic.csv) · [奇环核查](evidence/analytic-odd.csv)

### 延长观测后，五个截尾磁化时间是多少？

在独立审查后的补充实验中，把 βJ=1、全正初态的同一批条件观察到 T=700。此前截尾的热浴磁化在 L=4、6、8 分别于 332、499、665 步持续入带，Metropolis 在 L=6、8 分别于 331、419 步入带。新增时段使用同一传播程序，并用关联递推独立复核热浴。原先预定 320 步实验仍按该窗口报告截尾。[补充网格](examples/extended.json) · [补充原始曲线](evidence/extended/curves.csv.gz) · [补充汇总](evidence/extended/summary.csv) · [补充核查](evidence/analytic-extended.csv)

```sh
python3 -B spin_window.py --study examples/extended.json --out run-extended
python3 -B analytic_check.py run-extended > check-extended.csv
python3 -B spin_window.py -L 5 --initial 10110 --beta-j 0.45 --steps 63 --out run-odd
python3 -B analytic_check.py run-odd > check-odd.csv
```

## 与已有工作的关系

1. ALPS 文档取带正号的交换项，铁磁对应负耦合。本实验采用负号与正 J，并用三自旋手算能谱对齐符号和键数。它研究有限一维，温度扫描不用于推断相变。[ALPS Ising Model](https://alps.comp-phys.org/documentation/models/ising/)
2. Illinois 的二维案例以随机单点更新采样，明确区分 step 和 sweep，也给出热浴翻转条件。本实验以一步选点统一计费，完整传播概率后再读出期望，消除轨迹抽样噪声，代价是指数内存和时间。[Computing in Physics, Simulating an Ising Model](https://courses.physics.illinois.edu/phys498cmp/sp2022/Ising/IsingModel.html)
3. Levin、Peres、Wilmer 的第 3、4 章给出 Metropolis、Glauber 链以及总变差和混合时间的框架。本实验固定初态并用 TV 对照两项物理读数。书中的最坏初态混合时间是更强的量。[Markov Chains and Mixing Times](https://www.stat.berkeley.edu/~aldous/260-FMIE/Levin-Peres-Wilmer.pdf)

## 交付与验证

批次 20261201-60acf055，槽位 P01，研究类别 F。负责人为 P01 独立项目作者。源码、数值结果与作图脚本均为本项目编写，外部链接仅作研究参照。三自旋基准可用 `python3 -B v0_probe.py` 运行。[V0 实录](evidence/v0.txt) 与[测试实录](evidence/tests.txt)覆盖守恒、详细平衡、平稳性、解析极限、截尾与文件导出。独立审查状态与变更见[迭代记录](iterations.md)。
