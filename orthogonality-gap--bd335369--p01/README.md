# 小残差里的斜基底

当两列基向量的内积达到 **0.5** 时，分解仍可把原矩阵重构到 **4.00×10⁻²⁵** 的相对误差。这里的八列近共线矩阵给出了可复算的例子。对正在验证 QR 分解的读者，检查重构之外，再量一次 QᵀQ，就能区分这一例中的四种算法。

![八列 Läuchli 矩阵。左图是最大正交缺陷，右图是相对重构误差，两图横轴均为 k。](results/orthogonality.svg)

## 复现与检查

在此目录用 Python 3.9 及以上版本运行。生成矩阵、分解、作图和有理数复验都可离线完成。

```sh
python risk.py
python experiment.py --out reproduced
python audit.py reproduced
python plot.py reproduced/measurements.csv reproduced/orthogonality.svg
```

主扫描产生 660 行，十进制补充扫描产生 120 行，共 780 行，图可直接在浏览器打开。反例文件把 A、Q、R 按**列**保存，`factors.CGS.metrics.worst_i` 和 `worst_j` 为从 1 开始的列号。`gram.csv.gz` 可解压为 CSV，按 grid、n、precision、k、method 和列号过滤。以上命令输出到新的 `reproduced` 目录，便于和随附的结果逐项比较。[原始测量](results/measurements.csv) · [全部 49,400 个上三角内积](results/gram.csv.gz) · [八列首次越线的输入和因子](results/witness-n8.json) · [运行环境](results/environment.json)

## 首次越线发生在哪一列

A 的第一行全是 1，下方为 μI。随着 μ 变小，列越来越难分开。其 Gram 矩阵在数学上等于 11ᵀ+μ²I，其中 1 是全一列向量；于是 κ₂(A)=hypot(√n,μ)/μ。实验按 n=4、8、16 与 μ=2⁻ᵏ 扫描，k 取 0 到 54 的每个整数。分解采用 binary64，打点用 75 位十进制计算。

记 **D** 为 maxᵢⱼ|(QᵀQ−I)ᵢⱼ|，**B** 为 ‖QR−A‖F/‖A‖F。表中每行给出首次同时满足 CGS 的 D>10⁻³、B<10⁻¹²，且同一输入 CGS2 的 D<10⁻¹² 的网格点。最坏列对只在非对角中选取；D 也包括列长度误差。

| 列数 n | 首次 k | 实际 κ₂ | 最坏列对 | CGS 的有符号内积 | CGS 的 B | CGS2 的 D |
|---:|---:|---:|:---:|---:|---:|---:|
| 4 | 26 | 1.34×10⁸ | 2, 3 | +0.500 | 3.70×10⁻²⁵ | 2.22×10⁻¹⁶ |
| 8 | 23 | 2.37×10⁷ | 7, 8 | −0.00450 | 6.64×10⁻¹⁷ | 1.94×10⁻¹⁶ |
| 16 | 22 | 1.68×10⁷ | 13, 14 | +0.00121 | 5.01×10⁻¹⁷ | 2.83×10⁻¹⁶ |

在预先指定的八列样本上，单遍 CGS 与 MGS 都要算 28 次列投影。CGS 先对同一向量求出全部系数，MGS 每次更新残量后再求下一个系数。CGS2 算 56 次并把两遍系数都计入 R。Householder 依次反射，每列投影次数这一指标只适合前三种算法。表中各值取三位有效数字。

| 算法 | k=26 的 D | k=26 的 B | k=28 的 D | k=28 的 B |
|:---|---:|---:|---:|---:|
| CGS | 0.500 | 4.00×10⁻²⁵ | 0.500 | 1.00×10⁻²⁵ |
| MGS | 1.05×10⁻⁸ | 6.79×10⁻²⁵ | 2.63×10⁻⁹ | 1.70×10⁻²⁵ |
| CGS2 | 2.22×10⁻¹⁶ | 5.55×10⁻¹⁷ | 2.33×10⁻¹⁶ | 1.30×10⁻¹⁷ |
| Householder | 3.60×10⁻¹⁶ | 2.08×10⁻¹⁶ | 3.57×10⁻¹⁶ | 1.30×10⁻¹⁷ |

## 精度和控制输入

附加实验使用 n=12、μ=10⁻ᵏ、k=0,…,14，比较 binary64 与逐标量舍入的 binary32。‖QᵀQ−I‖F 首次达到 0.1 时，binary32 的 k=3，binary64 的 k=8。两个精度都找到重构误差 ≤50ε、单遍严重失去正交性且双遍与反射基线仍低于 100nε 的同输入见证；ε 指 1 与下一个浮点数的间距。Python 运算以 binary64 执行，binary32 通过 pack/unpack 对每次加、减、乘、除和平方根的结果舍入。这一实现模拟标量运算，不衡量硬件吞吐。[预注册与反驳条件](evidence/protocol.md) · [登记参数补充](evidence/registered-protocol.md) · [判定明细](results/summary.json)

单位矩阵上四法皆得 D=B=0。n=8、μ=2⁻²⁶ 的反序列保持 CGS 的 D=0.5，该矩阵族的列高度对称。μ=0 的秩一输入让三种 GS 在第二列遇到零范数，而 Householder 给出 B=D=0；此时 R 退化，薄 Q 中额外的正交列不可据以证明输入满秩。[控制输入结果](results/controls.json)

文献的稳定性界带有数值非奇异等前提。单个结构族上的首次越线只定位离散参数网格，不能推出任意矩阵的临界条件数。此实验还使用固定的串行累加顺序，不测 FMA、向量归约、计时或实际下游求解器性能。实作与理论背景、精度假设及参照差距见[参照阅读](evidence/references.md)。

## 同谱变换之后，两遍投影何时也会失效

令列数为 15，行数为 16。对同一精确实数矩阵，左乘元素为 ±1/4 的正交 Hadamard 矩阵，奇异值全都保持。旋转后每个元素只有两个候选值 (1+μ)/4 和 (1−μ)/4。若把这两个数写入指定精度时都舍入为 0.25，所有列都相同，实际存储的矩阵只剩秩一。稀疏表示仍在各自行上直接存储 μ。

将 μ 设为 10⁻ᵏ，逐个扫描 k=0,…,18。下表列出稠密表示**最后一个仍满列秩的网格点**。此时两遍投影已产生接近 1 的 D，而同一精度下的反射分解仍维持小缺陷。此处储存矩阵在数学意义上满秩，但 κ₂u 已分别约为 1.94 和 7.75，超出“两遍足够”的数值满秩前提所能保证的范围。

| 精度 | 最后满秩 k | 稠密存储 κ₂ | 稀疏 CGS2 的 D | 稠密 CGS2 的 D | 稠密 Householder 的 D | 首次存储秩一的 k |
|---|---:|---:|---:|---:|---:|---:|
| binary32 | 7 | 3.25×10⁷ | 1.67×10⁻⁷ | 0.99999996 | 6.21×10⁻⁷ | 8 |
| binary64 | 16 | 6.98×10¹⁶ | 1.78×10⁻¹⁶ | 0.99999966 | 7.89×10⁻¹⁶ | 17 |

![单、双精度下一遍和两遍 CGS 的正交缺陷。实线为稀疏表示，虚线为同谱变换后写入的稠密表示；阴影表示稠密输入已退化至秩一。](coordinates/coordinates.svg)

存储后的条件数用实测的两个舍入值 z₊、z₋ 单独计算。令 α=2(z₊+z₋)，β=2(z₊−z₋)，则存储矩阵的 Gram 精确为 α²11ᵀ+β²I。β≠0 时条件数为 √(15α²+β²)/|β|；β=0 时记为无穷。结果表保留 z₊、z₋ 的浮点十六进制和 α、β 的精确分数。76 个输入对应 304 次分解；三种 GS 在秩一输入上合计报告 39 次第二列零范数，Householder 仍能给出薄 QR。[输入、秩与条件数](coordinates/stored-inputs.csv) · [逐法原始结果](coordinates/solver-results.csv)

另用评审提供的精确二进制样本排除“输入舍入先改变奇异值”这一解释。n=8、μ=2⁻²⁵，补零后的稀疏矩阵及其 Walsh 变换都可以由 binary64 精确存储。单遍 CGS 的 D 分别为 0.06962 和 0.14286，在完全相同的数学 Gram 下跨过了 0.1。两遍 CGS 均保持在 4.5×10⁻¹⁶ 以下。另一项控制把条件数增至 2⁴⁰，但列沿坐标轴方向，四种方法的 D 和 B 均为零。[外部反例复测](coordinates/external-controls.json)

V3 的输入预设和变换规则保留在[扩展预记](evidence/extension-plan.md)。重做扩展并核对输出可运行以下命令。复验直接用精确分数检查存储 Gram，并以 95 位十进制重算成功分解的诊断。

```sh
python coordinates.py --out reproduced-coordinates
python audit_coordinates.py reproduced-coordinates
python coordinates.py --out reproduced-coordinates --redraw reproduced-coordinates/redrawn.svg
```

## 软件与证据

[分解与高精度测量](qr_lab.py) · [主扫描](experiment.py) · [有理数复验](audit.py) · [阶段记录](evidence/stages.md) · [立项目标](BRIEF.md)。另有可选的 SciPy/LAPACK 基线核查，使用 `python lapack_check.py`。已在 30 个样本上运行，独立反射实现和 LAPACK 均保持小正交缺陷；完整数值及版本见[对照记录](evidence/lapack.json)。

完整性审计重算全部内积并交叉核对见证。用 `python challenge_audit.py` 可在临时副本上重做五类破坏试验。[修复前](evidence/challenges-v1.txt) · [修复后](evidence/challenges-v2.txt)

审计脚本会核对全部 Gram 条目；重构残差的独立因子核算覆盖见证行。如需检查归档中每一行的重构残差，可在同一运行环境重新生成主表并逐字节比较。终验已执行该项比较。

~~~sh
python -B experiment.py --out replay-full
cmp results/measurements.csv replay-full/measurements.csv
~~~
