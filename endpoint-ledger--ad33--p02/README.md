# 端点余量

在双指数求积中，横坐标可能已经等于浮点数 1，离右端点的真实距离却仍有上百位十进制指数的表示空间。这个可复现实验把同一组节点交给两种回调，按实际函数调用次数与开区间中点公式比较，并检验已知峰中心时的分段积分。默认算例是积分值恰好为 2 的右端平方根奇异函数。

![左图显示右端平方根误差随调用次数变化，中图比较截尾质量与实际误差，右图展示窄峰真误差与层间差。](evidence/comparison.png)

## 跑一个算例

在本目录运行下列命令。核心计算、数据生成和测试仅用 Python 3.9+ 标准库，本次原始记录使用 CPython 的 53 位尾数浮点数。

```sh
python3 -B ledger.py --family right-power --alpha 0.5 --levels 11 --budget 8193
python3 -B ledger.py --family peak --center 0.47913 --width 1e-12 --tol 1e-8
python3 -B ledger.py --family polynomial --format json
python3 -B ledger.py --family left-log --format csv
```

默认输出可与[终端演示记录](evidence/demo.txt)按参数对照。表内 `calls` 是累计实际函数调用，`round` 是舍入到端点的节点数，`skip` 是实际跳过的节点数。`delta` 是相邻完整层估值之差的绝对值，`stop=FALSE` 标出层间差满足绝对容差、解析真误差仍超标的层。若容差落在误差包围区间内、无法判定是否达标，终端显示 unknown，CSV 记 unknown，JSON 记 null。程序继续运行以记录后续行为。`first_target` 和 `first_delta_stop` 分别报告首次真误差达标层和准则首次触发层，层号从 0 开始。JSON 保留完整诊断，CSV 每行对应一种方法的一层。

| 参数 | 范围与含义 |
|---|---|
| `--family` | `right-power`、`left-power`、`right-log`、`left-log`、`constant`、`polynomial`、`peak` |
| `--alpha` | 幂奇异指数，0 ≤ α < 1 |
| `--center`、`--width` | 峰中心在 (0,1)，宽度在 [10⁻¹⁵,1] |
| `--cutoff` | 变换变量 t 的截断半径 L，在 [0.5,6] |
| `--initial`、`--levels` | 初始半区间数 1–65536，最多细化 1–18 层；初始步长为 L/initial |
| `--budget`、`--tol` | 每种双指数方法各自的累计函数调用上限 1–250000，正有限绝对容差 |

预算只容纳完整网格。例 `--budget 8` 时，默认起始网格有 9 个点，朴素版跳过两个，余量版在第一次调用前便报告预算不足。参数越界时命令以状态码 2 退出。

## 方法与公平性

在 [0,1] 上取 x(t)=1/(1+exp(−π sinh t))。先算 q=exp(−|π sinh t|) 和最近端点距离 d=q/(1+q)。左半轴 x=d，右半轴 x=1−d，两侧同用 x′(t)=π cosh(t)d(1−d)。每次将 [−L,L] 的区间数翻倍，保留旧节点的加权函数值，端点半权，使用 `math.fsum` 求和。

- `rounded` 从已经舍入的 x 计算函数，跳过舍入到端点的所有节点。左端可直接表示小 x，这使舍入影响具有方向性。
- `distance` 另传 d 与方向，用 d 求敏感侧的幂或对数，在远侧对数使用 `log1p`。峰函数在左侧用 d−c，在右侧用三项补偿求和 1−c−d 表示峰心偏移。两种方法共享变换、权重和截断。支持的 L 上界令 q 保持正值，支持的 α 让权重与幂分别求值时保持有限。
- 对每一个已完成的双指数层，开区间中点法在 (i+1/2)/n 处独立调用 n 次，n 取该层 `calls`。双指数法跨层复用已算节点。同一层的中点结果是一项独立预算对照，扫描多层时每层中点代价分别计算。
- 幂函数的解析值为 1/(1−α)，负端点对数为 1，常数 1 为 1，x(1−x) 为 1/6。峰函数为 w/((x−c)²+w²)，解析值为 atan((1−c)/w)+atan(c/w)。
- `tail_mass` 用对应原函数单独计算 [0,d(L)] 与 [1−d(L),1] 的积分质量。幂函数的闭式为 [d^(1−α) − expm1((1−α)log1p(−d))]/(1−α)。该列用于诊断，估值始终保留截尾效应。

## 实验结果

[38 组参数与终止情况](evidence/study.json)对应[649 条逐层原始记录](evidence/layers.csv)。α 扫描固定 L=5、逐层缩小步长。截尾扫描取 L=2、3、4、5、6，令同一层各截断的步长相等。另测四种光滑或对数对照、三种峰宽和四种预算。

| 算例 | 实测结果 | 解释 |
|---|---|---|
| 右端 α=0.5，L=5，513 个节点 | 94 个 x 舍入到 1。朴素误差 1.3900×10⁻⁸，余量结果为 2.0 | 以真值处一个 ULP 作误差分母下限，误差比为 3.13×10⁷，超过预定 100 倍阈值 |
| 同一幂函数，8193 个节点 | 朴素版实际调用 6696 次，层差 3.13×10⁻¹¹，真误差 1.52×10⁻⁸ | 容差 10⁻¹⁰ 时首次报告收敛。余量版 8193 次调用返回 2.0，同次数中点误差 6.68×10⁻³ |
| 光滑多项式，2049 个节点 | 两种方法绝对误差均为 9.25186×10⁻¹⁸ | 对照组在这一层无可辨别的精度收益 |
| 右端 α=0.99，h=1/128 | L 从 2 增至 6，余量误差从 89.231 降至 0.17699；L=5 的两种误差比只有 7.09 | L=5 的解析截尾质量仍有 9.71827。加密固定窗口无法补回这些积分 |
| 峰宽 10⁻¹²，c=0.47913 | 余量版第 1 层用 17 次调用，层差 1.12×10⁻⁹，真误差 3.14159 | 容差 10⁻⁸ 时已误停。宽度增到 10⁻² 时，余量版在第 9 层首次满足真误差目标 |

表中“真误差”对照给定浮点输入所对应的数学积分值。幂、常数、对数及多项式使用精确有理数参考。峰函数的两个 atan 先以倒数和 π/4 恒等式约简到 [0,1/2]，再以 192 位二进制定点上下舍入求交错级数，用首个遗漏项界定余项；π/4 由 Machin 恒等式包围。JSON 的 `reference` 是显示用近似值。代码在舍入输出之前，用精确分数将容差同误差上下界比较。`abs_error` 给出估值到参考区间中点的距离，`error_lower` 和 `error_upper` 向外舍入。误差比以 max(余量误差, ulp(参考值)) 为分母；左图使用一 ULP 绘图下限，原始表保留零值。

若要求多项式绝对误差 ≤10⁻²⁰，第 4 层即使与显示的 1/6 一致，实际误差仍是 1/108086391056891904，判为误停。近端峰镜像检查覆盖左右端各 1、8、64 个 2⁻⁵³ 距离及两种宽度。距右端 2⁻⁵⁰、宽 10⁻¹⁵ 时，16,385 次调用的积分估值从 2.292415705709528 变为 2.2970416446456885，后者距参考值 5.917×10⁻¹⁶。两侧 12 组的成对估值均匹配，最坏绝对误差 1.75×10⁻¹⁴。[修复前](evidence/boundary-before.json) · [修复后](evidence/boundary-after.json)

## 已知峰心时如何分配同一预算

```sh
python3 -B peak_phase.py --outdir reproduced
python3 -B peak_phase.py --center 0.626371 --width 1e-12 --budget 4098
```

比较完整区间与在 c 处分成 [0,c]、[c,1] 的方法。两子区间使用相同层数，预算均分；实现直接从子区间余量计算到峰心的距离。两种方法的总调用上限均为 4098，完整区间末层实用 4097 次，分段末层各用 2049 次。全程复用旧节点，记录首次层差停止、首次错误停止及首次真误差达标时的实际调用数。

默认固定宽度 10⁻¹²、L=5、容差 10⁻⁸。7 个中心覆盖完整区间起始网格一格的两个端点、格中点及四个其他位置。完整区间在 5 个格内峰位均于 33 次调用误停；位于或对齐浮点网格节点的另两个峰使积分被严重高估，未触发停止。7 个峰位的完整区间均未达到误差目标。已知峰心的分段积分在 1026–2050 次调用间全部达标，4098 次调用时最坏绝对误差为 1.11×10⁻¹⁵。这个对照依赖已知 c，中心未知时仍需要额外信息；采样范围也只覆盖所测网格单元和宽度。[126 条逐层记录](evidence/phase-layers.csv) · [峰位与首次达标调用数](evidence/phase-summary.json)

![七个峰位的完整区间与按峰心分段的最终绝对误差，虚线为容差。](evidence/phase-comparison.png)

## 复现与验收

```sh
python3 -B probe.py
python3 -B -m unittest -v test_ledger
python3 -B study.py --outdir reproduced
```

最小探针及其[原始舍入节点](evidence/v0.json)可独立运行。14 项测试覆盖解析值、镜像、截尾、假设、漏峰误停、等预算中点、实测函数调用计数、参数边界与 CLI 异常，并检查亚 ULP 容差、atan 包围界、镜像峰偏移与独立峰位分段。可将生成的 `reproduced/layers.csv` 与归档逐行比较。不同系统的 libm 可能改变末位。图已随附，若环境已安装 Matplotlib，可运行 `python3 -B figure.py --source reproduced/layers.csv --out reproduced/comparison.png` 重新绘图。使用 `python3 -B figure.py --phase-source reproduced/phase-summary.json --out reproduced/phase-comparison.png` 绘制分段对照图。

## 参照与差距

- Boost.Math 说明利用额外回调参数传入最近端点的距离。本项目复现该机制并公开跳点计数；区间固定为 [0,1]，被积函数来自内置族。[Boost.Math 双参数回调](https://www.boost.org/doc/libs/1_70_0/libs/math/doc/html/math_toolkit/double_exponential/de_tanh_sinh_2_arg.html)
- mpmath 的数值积分文档示范在有内部结构时分割区间。这里先固定单区间观察错误停止，再以已知峰位作为分割点，对照每个峰位的实际调用数。[mpmath Numerical integration](https://mpmath.org/doc/1.3.0/calculus/integration.html)
- Trefethen、Nakatsukasa、Weideman 第 8 节与图 13 对照节点聚集、离散误差和截尾。本文用固定步长扫截断区间，再用固定截断加密网格，研究目标集中在 binary64 的端点表示。[Exponential node clustering at singularities](https://people.maths.ox.ac.uk/trefethen/clustering.pdf)

原创代码、数据、图片与文档使用 [MIT 许可证](LICENSE)。外部资料通过链接引用。
