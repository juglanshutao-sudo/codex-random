# 封闭漫反射腔里，残差变小就足够了吗？

想把每块面片的辐射度绝对误差控制在 **10⁻⁵**？在随附的八面片高反射腔中，Anderson 迭代第 15 次计算的残差是 7.08×10⁻⁶，离有理数精确解仍有 3.68×10⁻⁴。第 21 次才同时满足真实误差和收缩上界阈值。每个数据点代表一次实际求得的面片间照射量。

在本目录运行首个实验（已安装 Python、NumPy 时）。

```sh
python cavity.py run examples/strong.json --out runs/first
```

![同预算比较普通迭代与 Anderson 混合的真实误差、残差和收缩上界](demo/strong-convergence.png)

## 复现实验

记录环境为 CPython 3.12.14、NumPy 2.3.5、Matplotlib 3.10.8。数值入口仅需 NumPy。空环境可先执行 `python -m pip install -r requirements.txt`。运行后终端列出两种方法首次通过阈值的乘法次数、预算末尾误差、重启数和负候选数。

```sh
python verify.py
python audit.py demo/strong
python figure.py demo/strong runs/first/convergence.png
python cavity.py make --coupling 0.045 --reflectance 0.997 --contrast 0.03 > my-case.json
python cavity.py run my-case.json --budget 120 --memory 3 --target 0.00001 --out runs/my-case
```

输出目录须为新路径。保留的 `case.json` 是完整模型，`summary.json` 包含设置、独立参考解、条件数估计、参考解证书与多种停止指标，`trace.csv` 保存各步向量及诊断。八面片生成器固定两个四片环，每片各把 (1−coupling)/2 的照射份额传给两个邻片、coupling 传给另一区对应面片。contrast 是反射率的绝对跨度。可用 `--uniform-source` 把局部源改成均匀源。自建 JSON 也可直接输入，例如：

```json
{"F": [[0, 1], [1, 0]], "rho": [0.9, 0.6], "emission": [1, 0]}
```

F 的行列顺序与两个向量一致，支持 1–256 个面片和有限非负数。可通过可选数组 `areas` 输入各片正面积，默认均为一。读入时检查形状、面积加权互易 AᵢFᵢⱼ=AⱼFⱼᵢ、封闭性（行和为一，绝对容差 10⁻¹²）及实际输入的严格收缩性；互易检验采用相对容差 10⁻¹²。ρ 必须小于一。预算范围 1–10000，记忆深度 1–32。生成器版例子中的数值为归一化单位。若发射输入单位是 W/m²，则 J、残差及误差单位均为 W/m²。

## 停止决策怎么读

写成 H=FJ，g(J)=E+ρ⊙H，r=g(J)−J。矩阵 F 非负，各行和为一，q=‖diag(ρ)F‖∞=max ρ。由 ‖J−J★‖∞ ≤ ‖r‖∞ + q‖J−J★‖∞ 得误差上界 ‖r‖∞/(1−q)。程序按实际输入的行和计算 q。对给定绝对容差 t，实际求解时观察残差是否已降至 (1−q)t。相同预算在报告中可以同时看三列首达次数。

| 记录 | 如何使用 |
|---|---|
| first_residual / first_float_residual | 前者依据精确重算的残差，后者显示求解器在 float64 中首次看到残差 ≤ t |
| first_true / first_true_status | 只有此前每一行均已证实超标，才给出准确的首达次数。状态为 hit、budget_exhausted 或 undetermined |
| first_certified_hit | 最早被证明误差 ≤ t 的行，即使更早的行因区间跨阈值而无法分类 |
| first_bound | 精确残差除以 1−q 后首次 ≤ t，提供可核验的停止证书 |
| final_error / final_error_interval | 有精确参考解时给出预算末尾的误差，其他情况返回空值和向外取整的误差区间 |

每条记录的 J 是本次被评估的状态。第一次从 J=0 求 FJ，第 k 行的 next_step 产生下一状态。两个方法均使用实际 F@J，遇到浮点固定点后继续计费至相同预算。一步稠密交换需 O(n²) 浮点运算，混合另需 O(nm²) 最小二乘工作。每条轨迹还会为审计单独进行一次精确残差检查，其成本和参考解计算成本都独立于求解器的乘法预算。这些检查的结果不会反馈给迭代。diagnostic_rows 给出两个方法的状态检查总数。这里没有实测墙钟加速比。

**如何看待舍入。** JSON 中的数字先转为 binary64。证书以每个已读入浮点数以及每个存储状态的精确有理数值重建模型；生成迭代本身仍用 float64。至多 12 片时，独立有理数消元给出 `reference_exact`。13–256 片时，设近似参考为 y，用精确残差求半径 R=‖r(y)‖∞/(1−q)，令 d=‖J−y‖∞，真实误差落在 [max(0,d−R),min(d+R,‖r(J)‖∞/(1−q))]。若稠密浮点消元失效，可用零向量提供有效但较宽的参考区间。每步先按有理数与目标比较，再将端点向外取整供保存；区间跨阈值时保存 undetermined。大系统的证书计算有额外内存、时间开销。条件数只作诊断。`oracle_residual` 给出显示用浮点参考向量的独立残差。

混合用最近 m+1 个残差建立仿射组合，消去最后一个系数后以 SVD 最小化二范数。欠秩（相对截断 10⁻¹²）、系数绝对和超过 10⁵、负分量或非有限候选会清除历史并退回普通步；实际行中保存秩、权重绝对和、候选最小值与原因。全腔有符号失衡按 ∑Aᵢ[Eᵢ−(1−ρᵢ)Hᵢ] 用浮点记录，在精确互易、封闭模型中等于 ∑Aᵢrᵢ。正负局部残差可能相互抵消，因此能量失衡只作额外诊断。

## 原始结果

预先登记了假设、负控、预算和指标。五种场景共 800 条逐步观测。表中预算为 80，t=10⁻⁵，m=4。“>80”表示预算内未达标，不能据此推断确切成本比。[实验协议](docs/protocol.md) · [逐次原始记录](demo/strong/trace.csv)

| 场景（局部源，另有标注） | 普通 / 混合首次达到真实误差目标 | 混合首次达到残差 / 上界目标 | 第 80 次普通 / 混合误差 |
|---|---:|---:|---:|
| 强交换 0.10，最高 ρ=.995 | >80 / 21 | 15 / 21 | 2.79 / 1.29×10⁻¹³ |
| 弱交换 .002，最高 ρ=.995 | >80 / 9 | 9 / 11 | 6.65 / 7.43×10⁻¹⁴ |
| 低反射，最高 ρ=.3 | 9 / 7 | 7 / 7 | 1.20×10⁻¹⁷ / 1.20×10⁻¹⁷ |
| 黑腔，ρ=0 | 2 / 2 | 2 / 2 | 0 / 0 |
| 均匀源，均匀 ρ=.999 | >80 / 3 | 3 / 3 | 924 / 8.30×10⁻¹¹ |

黑腔是加速无收益的负控，第一步产生精确解，第二次乘法验证它。高反射均匀腔理想解析值约为 1000。重算后的五个案例保留原先首达次序，末尾误差依据输入模型的精确解更新。逐行存档包含浮点残差和有理数残差，可用只依赖 Python 标准库的 `audit.py` 从原始 F、ρ、E 和 J 核对。该审计程序直接求照射量、回代方程并验证误差区间和首次达标记录。

这些结果支持本协议的三项预测。强弱交换两种场景的外推收益不同；这五个固定模型不足以给出所有几何、墙面温度或反射率上的平均加速比。几何互易和守恒检查无法单独证明某个输入矩阵可由真实腔体实现。

## 同心球解析基准

将外球面积归一为 1，内球面积设为 a=(r/R)²。内球向外球的视因子为 1，外球向内球的份额为 a，剩余 1−a 返回外球自身。对内外反射率 (1/2, 3/4)、发射 (1, 0)，两条标量交换方程给出 J外=6a/(2+3a)，J内=1+J外/2。a=1/2 时的解析解是 (10/7,6/7)。普通迭代用了 30 次，混合用了 4 次。验收另外覆盖 a=1/16、1/4 和 3/4。这项验证使用不等面积表面、非对称 F、面积加权互易和全腔能量平衡。[本次原始轨迹](demo/spheres/trace.csv) · [几何视因子出处](https://www.comsol.com/blogs/computing-view-factors-with-the-heat-transfer-module)

```sh
python cavity.py spheres --area-ratio 0.25 > my-spheres.json
python cavity.py run my-spheres.json --out runs/my-spheres
python audit.py runs/my-spheres
```

## 研究参照与边界

| 参照与阅读位置 | 这里可复核的能力 | 仍有的差距 |
|---|---|---|
| Walker & Ni，Algorithm AA 和式 (1.1)，第 1716 页。论文对无截断线性情形给出与 GMRES 的联系。[原文](https://users.wpi.edu/~walker/Papers/Walker-Ni%2CSINUM%2CV49%2C1715-1735.pdf) | 仿射残差最小化、有限记忆、秩与外推系数记录 | 有限窗口、非负约束与重启限制了上述等价结论的直接应用 |
| COMSOL 6.4，View Factor Evaluation，开头的离散照射量定义与网格方法列表。[手册](https://doc.comsol.com/6.4/doc/com.comsol.help.heat/heat_ug_theory.07.056.html) | FJ 暴露为收费算子，输入矩阵可以逐片检查 | 本研究使用显式交换矩阵，未实现几何网格积分、遮挡和镜面反射 |
| COMSOL，Computing View Factors，View Factor Definition 与 Two Concentric Spheres 解析基准。[案例](https://www.comsol.com/blogs/computing-view-factors-with-the-heat-transfer-module) | 由真实同心球解析几何构造不等面积的两表面矩阵，复核四种面积比与热平衡 | 只覆盖同心球解析几何；一般形状仍需用户提供外部计算的视因子 |

观察来自上述论文、手册和解析案例。由此推断的教学需求是让学习者对同一计算预算同时看到残差、误差和守恒情况。当前实验没有用户调查或实物传感器测量。核心难点是重复残差列引起的秩亏与外推放大，以及强反射使停止阈值与绝对误差之间出现数量级差异。

## 阶段和来源

- **V0** 先记录协议，用独立的标准库脚本运行 3 个均匀双面片模型，各 5 次真实更新。ρ=.999 时初始残差 1、解析误差约 1000；ρ=0 时两者同为 1。命令为 `python evidence/v0/probe.py`。[原始 CSV](evidence/v0/raw.csv)
- **V1** 完成可调八面片生成器、自定义 JSON、两条等预算轨迹、独立求解、原始存档和图。冻结版的 800 条记录通过原验证，独立审查随后找出两个旧验收未能捕获的精度反例。
- **V2** 回放三份独立审查。近全反射反例的解从 2⁵⁴ 修正为 2⁵³；大振幅反例第 3 次的浮点残差为零，而真实误差恰为 1/18。修正后的程序对目标 10⁻⁵ 给出未达标，对可达目标 0.06 给出首次达标为 3。[冻结对照和重放命令](evidence/v2/README.md)
- **V3** 引入不等面积闭腔、同心球几何输入和面积加权守恒。增加从保存的状态独立复算的标准库审计程序。运行 `python verify.py` 检查六种场景的 960 条记录、两个 V2 反例的 24 条记录，以及较大系统的区间判定。
- `examples/` 中的六套模型、`demo/` 数值与图、V0 输入与结果是此项目原创的合成数值实验，可按 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) 使用。外部参考文献仅链接。依赖使用其各自许可证：[NumPy BSD-3-Clause](https://github.com/numpy/numpy/blob/v2.3.5/LICENSE.txt)、[Matplotlib 项目许可证](https://matplotlib.org/stable/project/license.html)、[Python PSF License](https://docs.python.org/3/license.html)。

[独立初审、修正记录与冻结版本复验](REVIEW.md)
