# 封闭漫反射腔里，残差变小就足够了吗？

想把每块面片的辐射度绝对误差控制在 **10⁻⁵**？在随附的八面片高反射腔中，Anderson 迭代第 15 次计算的残差是 7.08×10⁻⁶，离直接解仍有 3.68×10⁻⁴。第 21 次才同时满足真实误差和收缩上界阈值。每个数据点代表一次实际求得的面片间照射量。

在本目录运行首个实验（已安装 Python、NumPy 时）。

```sh
python cavity.py run examples/strong.json --out runs/first
```

![同预算比较普通迭代与 Anderson 混合的真实误差、残差和收缩上界](demo/strong-convergence.png)

## 复现实验

记录环境为 CPython 3.12.14、NumPy 2.3.5、Matplotlib 3.10.8。数值入口仅需 NumPy。空环境可先执行 `python -m pip install -r requirements.txt`。运行后终端列出两种方法首次通过阈值的乘法次数、预算末尾误差、重启数和负候选数。

```sh
python verify.py
python figure.py demo/strong runs/first/convergence.png
python cavity.py make --coupling 0.045 --reflectance 0.997 --contrast 0.03 > my-case.json
python cavity.py run my-case.json --budget 120 --memory 3 --target 0.00001 --out runs/my-case
```

输出目录须为新路径。保留的 `case.json` 是完整模型，`summary.json` 包含设置、独立参考解、条件数与两套停止指标，`trace.csv` 保存各步向量及诊断。第三步生成器固定两个四片环，每片各把 (1−coupling)/2 的照射份额传给两个邻片、coupling 传给另一区对应面片。contrast 是反射率的绝对跨度。可用 `--uniform-source` 把局部源改成均匀源。自建 JSON 也可直接输入，例如：

```json
{"F": [[0, 1], [1, 0]], "rho": [0.9, 0.6], "emission": [1, 0]}
```

F 的行列顺序与两个向量一致，采用 1–256 个等面积片和有限非负数。文件读入时检查形状、互易性（对称）、封闭性（行和为一）和收缩性。ρ 必须小于一。预算范围 1–10000，记忆深度 1–32。生成器版例子中的数值为归一化单位。若发射输入单位是 W/m²，则 J、残差及误差单位均为 W/m²。

## 停止决策怎么读

写成 H=FJ，g(J)=E+ρ⊙H，r=g(J)−J。矩阵 F 非负，各行和为一，q=‖diag(ρ)F‖∞=max ρ。由 ‖J−J★‖∞ ≤ ‖r‖∞ + q‖J−J★‖∞ 得误差上界 ‖r‖∞/(1−q)。程序按实际输入的行和计算 q。对给定绝对容差 t，实际求解时观察残差是否已降至 (1−q)t。相同预算在报告中可以同时看三列首达次数。

| 记录 | 如何使用 |
|---|---|
| first_residual | 残差首次 ≤ t，帮助定位过早停止 |
| first_true | 估计的真实误差首次 ≤ t；通过独立 LU 直接解，仅用于小规模研究 |
| first_bound | 残差上界首次 ≤ t，提供精确算术中的充分条件 |
| final_error | 用尽完全相同的乘法预算后的最大面片误差 |

每条记录的 J 是本次被评估的状态。第一次从 J=0 求 FJ；第 k 次记录的 next_step 用于产生下一状态。末行 budget_end 不再更新。两个方法都实际调用 F@J，连浮点固定点也继续计费至预算结束。直接解和条件数等研究诊断在两条轨迹之外计算。稠密直接消元复杂度 O(n³)，传递矩阵乘法 O(n²)，Anderson 的小型最小二乘另需 O(nm²) 运算；相同预算只衡量传递算子调用。初值为 0，负候选检查在外推后、下一次乘法前进行。

混合用最近 m+1 个残差建立仿射组合，消去最后一个系数后以 SVD 最小化二范数。欠秩（相对截断 10⁻¹²）、系数绝对和超过 10⁵、负分量或非有限候选会清除历史并退回普通步；实际行中保存秩、权重绝对和、候选最小值与原因。约定面积为一时，全腔有符号失衡为 ∑E−∑(1−ρ)H，互易与封闭使它等于 ∑r。正负局部残差可能相互抵消，因此能量失衡只作额外诊断。

## 原始结果

预先登记了假设、负控、预算和指标。五种场景共 800 条逐步观测。表中预算为 80，t=10⁻⁵，m=4。“>80”表示预算内未达标，不能据此推断确切成本比。[实验协议](docs/protocol.md) · [逐次原始记录](demo/strong/trace.csv)

| 场景（局部源，另有标注） | 普通 / 混合首次达到真实误差目标 | 混合首次达到残差 / 上界目标 | 第 80 次普通 / 混合误差 |
|---|---:|---:|---:|
| 强交换 0.10，最高 ρ=.995 | >80 / 21 | 15 / 21 | 2.79 / 1.23×10⁻¹³ |
| 弱交换 .002，最高 ρ=.995 | >80 / 9 | 9 / 11 | 6.65 / 2.13×10⁻¹⁴ |
| 低反射，最高 ρ=.3 | 9 / 7 | 7 / 7 | 2.22×10⁻¹⁶ / 2.22×10⁻¹⁶ |
| 黑腔，ρ=0 | 2 / 2 | 2 / 2 | 0 / 0 |
| 均匀源，均匀 ρ=.999 | >80 / 3 | 3 / 3 | 924 / 7.05×10⁻¹¹ |

黑腔是加速无收益的负控，第一步产生精确解，第二次乘法验证它。高反射均匀腔的解析值为 1000，有限精度下直接解和迭代解会相差约 10⁻¹⁰，即使计算得到的残差恰为零。上界推导使用精确算术，靠近舍入噪声时应同时查看 oracle_residual 与 condition_inf，避免将显示为零的残差用作严格浮点证书。复验逐行允许的加性误差是 32ε n max(1,‖J‖∞,‖J★‖∞)/(1−q)，其中 ε 为 float64 机器精度。

这些结果支持本协议的三项预测。强弱交换两种场景的外推收益不同；这五个固定模型不足以给出所有几何、墙面温度或反射率上的平均加速比。几何互易和守恒检查无法单独证明某个输入矩阵可由真实腔体实现。

## 研究参照与边界

| 参照与阅读位置 | 这里可复核的能力 | 仍有的差距 |
|---|---|---|
| Walker & Ni，Algorithm AA 和式 (1.1)，第 1716 页。论文对无截断线性情形给出与 GMRES 的联系。[原文](https://users.wpi.edu/~walker/Papers/Walker-Ni%2CSINUM%2CV49%2C1715-1735.pdf) | 仿射残差最小化、有限记忆、秩与外推系数记录 | 有限窗口、非负约束与重启限制了上述等价结论的直接应用 |
| COMSOL 6.4，View Factor Evaluation，开头的离散照射量定义与网格方法列表。[手册](https://doc.comsol.com/6.4/doc/com.comsol.help.heat/heat_ug_theory.07.056.html) | FJ 暴露为收费算子，输入矩阵可以逐片检查 | 本研究使用显式交换矩阵，未实现几何网格积分、遮挡和镜面反射 |
| COMSOL，Computing View Factors，View Factor Definition 与 Two Concentric Spheres 解析基准。[案例](https://www.comsol.com/blogs/computing-view-factors-with-the-heat-transfer-module) | 对照独立解析解，并检验封闭性和互易性 | 同心球内外表面一般面积不同。本版本使用等面积面片与普通对称互易，不能直接输入该两面不等面积模型 |

观察来自上述论文、手册和解析案例。由此推断的教学需求是让学习者对同一计算预算同时看到残差、误差和守恒情况。当前实验没有用户调查或实物传感器测量。核心难点是重复残差列引起的秩亏与外推放大，以及强反射使停止阈值与绝对误差之间出现数量级差异。

## 阶段和来源

- **V0** 先记录协议，用独立的标准库脚本运行 3 个均匀双面片模型，各 5 次真实更新。ρ=.999 时初始残差 1、解析误差约 1000；ρ=0 时两者同为 1。命令为 `python evidence/v0/probe.py`。[原始 CSV](evidence/v0/raw.csv)
- **V1** 完成可调八面片生成器、自定义 JSON、两条等预算轨迹、独立求解、原始存档和图。运行 `python verify.py` 可复核解析解、全部 800 条记录、守恒、误差界、错误输入与重启。局限有稠密内存、用户输入的等面积限制和浮点噪声地板。
- `examples/` 中的五套模型、`demo/` 数值与图、V0 输入与结果是此项目原创的合成数值实验，可按 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) 使用。外部参考文献仅链接。依赖使用其各自许可证：[NumPy BSD-3-Clause](https://github.com/numpy/numpy/blob/v2.3.5/LICENSE.txt)、[Matplotlib 项目许可证](https://matplotlib.org/stable/project/license.html)、[Python PSF License](https://docs.python.org/3/license.html)。
