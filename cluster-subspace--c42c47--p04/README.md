# 近重根的方向

对称矩阵的特征求解残差只有 **1.1×10⁻¹⁶**，最低两条轴仍可各转动 **45.01°**。同一对矩阵中，它们张成的平面只转了 **0.0405°**。若两次计算的数据矩阵略有不同，先问物理上要追踪的是一条轴还是整个模态簇。[复算此例](examples/mixed.json) · [原始输出](results/mixed.json)

![等范数扰动下，外隙收缩与主角超限区间](results/figure.png)

## 自己试一次

Python 3.10+、NumPy 与 SciPy；重新绘图还需 Matplotlib。随附 CSV、JSON、PNG 可直接打开。所有命令在项目目录执行。

```sh
python experiment.py case examples/mixed.json
python experiment.py case examples/boundary.json
python controls.py
work=$(mktemp -d)
python experiment.py case examples/rotation.json --out "$work/rotation.json"
python experiment.py sweep "$work/scan" --threshold 5
python figure.py "$work/scan" "$work/angles.png"
```

复制任意示例，修改按升序排列的三个无量纲本征值。加性输入可直接提供对称 3×3 数组 `E`，也可指定 `coupling` 的强度和方向 φ；`rotation` 用指定坐标平面和角度构造等谱矩阵 B=RARᵀ。三种模式互斥。`rtol` 控制分辨率掩码，默认 32 倍双精度机器 epsilon。输出完整 A、B、B 的本征值、投影矩阵和诊断量。输入文件是复开的实验条件；保存的输出也保留在 `input` 字段。所有写入命令要求全新目标。

## 怎么读数

1. 以 A=diag(1,1+δ,1+δ+g) 为基准。δ 是最低两值之间的间距，g 是第二与第三值之间的隔离。对 A、B 分别按升序取最低两根；发生交叉时名次定义允许成员变换。基线指标 `axis1_deg`、`axis2_deg` 将向量与反号视为同一轴。`matched_max_deg` 在两种簇内指派中选最大角更小者，用来识别纯换序。
2. 对两组正交基 U、V，SciPy 给出最大主角 θ；独立计算的投影差 ‖UUᵀ−VVᵀ‖₂ 应等于 sin θ。对应矩阵的 `solver_residual_b` 是 ‖BV₃−V₃Λᴮ‖₂（全三列）。`base_residual_fro` 是把扰动后的最低二列代回 A 的 ‖AV−VΛᴮ_low‖F。两种残差回答不同的问题。
3. 若 d=λ₃(A)−λ₂(B)>0，则 `sin_bound` 给出 ‖AV−VΛᴮ_low‖F/d。左乘 A 的第三特征向量后，每个正交补分量都被至少 d 的特征值差缩放；合并各列即得此上界。大于 1 的上界没有约束力。`weyl_isolated` 表示 g>2‖B−A‖₂，可保证整个线性扰动路径的外隙保持正值。
4. 若任一端的有关间隙不超过 rtol×该端谱范数，对应角度留空。内部重根可保留平面，外部重根下最低二簇无唯一平面。求解器仍会输出一个代表性投影。阈值仅是数值解释规则，不能证明应用中测量噪声足够小。

## 试验与反例

[事先列定的指标与否证条件](PLAN.md) · [2,268 行原始结果](results/scan/grid.csv) · [28 个超限区间](results/scan/thresholds.csv) · [退化控制及三角预言](results/controls.json)

固定 η=0.001，令 E₁₂=E₂₁=ηcos φ，E₂₃=E₃₂=ηsin φ，其余为零。E 的特征值恒为 −η、0、η，所有方向的扰动强度一致。改变 4 个 δ/η（10⁻⁵、0.1、1、10）、7 个方向和 81 个 g/η（从 64 每步缩至 2⁻¹⁄⁸ 倍，直到 1/16）。输入是构造矩阵，不需要随机数。

| 场景 | 轴与平面的实际表现 |
|---|---|
| δ/η=10⁻⁵，g/η=1000，φ=45° | 按序两轴分别 45.00993°、45.00994°，允许换序后最大角仍有 44.99009°；平面 0.040514°。 |
| g/η 逐渐缩小，以 5° 为阈值 | 四个内隙下，φ=90° 均最先超过；最后未超限 g/η=12.33769，第一个超限点为 11.31371。纯跨簇闭式 θ=½ atan2(2η,g)，给出连续阈值 g/η=2/tan(10°)≈11.34256。 |
| δ/η=10⁻⁵，g/η=0.5，φ=0° | **90°**。尽管第三轴与前两轴没有耦合，簇内二阶块的高根越过 λ₃，最低二簇吸收原第三轴；B 的实际外隙约 0.000500。见 [矩阵与投影](results/boundary.json)。 |
| 纯交换两个内部名次 | 排名基线产生 90°；最佳指派为 0°，平面也为 0°。精确重根、浮点相邻数、换号、跨簇 30° 与簇内 45° 的控制另见原始 JSON。 |

图左从大外隙向小外隙读，棕线的跳变落在两个样点之间；折线只辅助追踪。图右点和短棒表示采样区间。扫描域内投影恒等式最大偏差 9.99×10⁻¹⁶。5° 的最早方向仅在上述方向族和网格内判定；换阈值可重跑。数值和残差均为无量纲双精度，表格中的度数是角单位。模型范围限于静态三维实对称问题。

## 方法来源和近邻

以下材料于 2026-12-02 在线查阅。所有矩阵、实现、绘图和结果由本项目生成。

| 查阅材料 | 提取并核对的能力 | 本项目对照及范围 |
|---|---|---|
| [ScaLAPACK 指南，Error Bounds for the Symmetric Eigenproblem](https://netlib.org/scalapack/slug/node141.html) | 阅读 Further Details 关于最近特征值和整簇外隙的段落。 | 同时列出两种谱隙、两种角与残差。没有检验并行求解器的误差界。 |
| [David Bindel，2019-11-04 讲义，第 3 页](https://www.cs.cornell.edu/courses/cs6210/2019fa/lec/2019-11-04.pdf#page=3) | 阅读 Weyl 扰动与 Davis–Kahan 子空间残差界的对比。 | 为可手算三阶问题给出明确比较谱与 d；扫描边界发生交换的反例。 |
| [SciPy，subspace_angles 参考手册](https://docs.scipy.org/doc/scipy/reference/generated/scipy.linalg.subspace_angles.html) | 核对列空间、降序弧度以及同空间零角示例。 | 与投影谱范数、闭式旋角交叉验证，并保留求解器环境版本。[环境与汇总](results/scan/summary.json) |

历史近邻中的 sqrt-observer 检查 Kalman 协方差更新误差，flux-depth 检查热流反演截断，demag-window 检查天然剩磁方向的拟合窗口。这里可以独立调节簇内和簇外谱隙，直接观察特征排序穿越时的平面变化。登记明细见 [brief.json](brief.json)。原创代码按 MIT 许可，生成矩阵、结果和图按 CC0 1.0 提供，详情见 [许可](LICENSE.md)。
