# Stencil Wind · 一维平流实验台

匀速风将一团被动标量沿周期区间搬运。对同一组初值，一阶迎风格式会抹平峰顶、拓宽阶跃。这个可复现的有限体积实验测量 minmod 通量限制器能减少多少误差，并追踪每一步的质量、取值范围及总变差。适合用来检验数值输运代码，或在课堂上对照守恒与扩散。

![CFL 0.5 时的解析解、两种数值解及网格加密误差](evidence/transport.png)

### 运行

在本目录下使用 Python 3.12。生成单算例和主实验数据只需要 NumPy，绘图还需要 Matplotlib。开发与验证版本列在 requirements.txt。

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python wind.py run --shape hat --speed -1 --cells 127 --cfl 0.7 --phase 0.25 --time 0.413 --out my-run
python wind.py benchmark --out reproduction
python figure.py reproduction
python -m unittest discover -s tests -v
```

单算例目录中的 profile.csv 按单元保存位置、解析平均值及两个数值解，metrics.csv 给出两种格式的误差和诊断量。主实验将 384 条轨迹写入 cases.csv，并把两种方法按同一条件配对写入 pairs.csv。profiles.csv 提供图中两条代表性轨迹的所有单元值。summary.json 记录预设判据及汇总结果。命令会替换输出目录中同名文件。命令参数见 `python wind.py run --help`。

### 主实验结果

| 波形 | 满足误差比 ≤ 0.75 的对照 | 误差比中位数 | 最大误差比 |
| --- | ---: | ---: | ---: |
| 平滑余弦 | 72 / 72 | 0.0460 | 0.1137 |
| 矩形脉冲 | 72 / 72 | 0.4391 | 0.6094 |

误差比为 minmod 与一阶迎风终态平均绝对误差之比。四种分辨率、两个方向与三种相位的结果全部保留。整个 384 条轨迹中最大质量漂移为 8.61 × 10⁻¹⁶ 以内，初始取值范围的最大越界量为零，最大单步总变差增量为 8.89 × 10⁻¹⁶ 以内。96 条单位 CFL 对照的最大无穷范数误差为 3.34 × 10⁻¹⁶ 以内。[完整轨迹表](evidence/cases.csv) · [配对表](evidence/pairs.csv) · [机器可读结果](evidence/summary.json)

**研究标签：在声明范围内获得支持（V1 作者测量）。** 各相位与方向是确定性的条件覆盖，正反向在对称情形下相互关联。未知波形和速度场的表现无法由这些比例推断。矩形脉冲的局部边缘仍有扩散。单位 CFL 时两种方法并列，不能对接近零的误差比做准确率排序。

### 设计与验收

单位周期区间上的守恒方程为 ∂q/∂t + a∂q/∂x = 0。每个单元存储区间平均值。参考解在起点和终点均解析积分，余弦用 sinc 因子校正单元宽度，矩形脉冲用周期区间交集长度处理跨界与部分覆盖。负速度时按风向反转上游邻居。对任一算例，两种方法采用一致的步数和实际 CFL。使用 ceil(|a|tN/CFL) 个等长步，因此自选时间也恰好落在终点。

一阶迎风使用上游单元平均值作为面值。minmod 先计算顺风坐标中的相邻两段差分，异号时斜率为零，同号时采用绝对值较小的一段。面值加上 (1−|C|)/2 倍斜率，再以面通量之差完成守恒更新。C 为带符号 CFL。平滑区的抗扩散修正改善输运，极值附近的斜率限制会压平局部峰顶。

- **自变量**：波形、64/128/256/512 个单元、CFL 0.2/0.5/0.8/1、速度 ±1、初始偏移 0/0.25/0.5 个单元。终止时间 3/8。余弦的均值 0.5、振幅 0.45；单位高矩形脉冲原始支撑区间 [1/4,1/2)。
- **反驳条件**：对每种波形单独检查非单位 CFL 对照，达标率须 ≥90%；达标要求迎风误差为正且 minmod 误差 ≤ 其 75%。任何轨迹的质量漂移、初始全局范围越界、单步总变差上升超过 10⁻¹¹，或单位 CFL 轨迹的最大单元误差超过 10⁻¹²，均推翻联合假设。[预先固定的实验约定](docs/protocol.txt)
- **指标**：L1 为全域单元平均绝对误差，L∞ 为最大单元误差；质量为单位区间上的积分，TV 包含首尾邻接处。质量和界限均对初始化比较，TV 与前一步比较。所有轨迹采用双精度。误差针对单元平均值，无法表示单元内结构。

### 来源与责任

- Sweby 的论文给出 TVD 限制器区域，并对分段光滑数据检验了多种限制器。这里实现其中的 minmod，对两种波形逐条件报告误差与守恒诊断。[Sweby 1984, SIAM Journal on Numerical Analysis](https://doi.org/10.1137/0721062)
- LeVeque 第六章建立了高分辨率修正与有限体积格式之间的联系。此项目只处理匀速一维线性标量方程。[LeVeque 2002, High-Resolution Methods](https://doi.org/10.1017/CBO9780511791253.007)
- Clawpack 的周期平流算例展示多种方案的扩散与振荡。这里独立实现求解器和解析参考，并保存全部配对以供复算。[Clawpack 一维平流示例](https://www.clawpack.org/gallery/_static/notebooks/classic/advection_1d/advection_1d.html)

批次 20261201-33f78d6c，P02 项目负责人。目录 stencil-wind--33f78d6c--p02。源码、图与数据为本项目生成，文献仅供引用。依赖为 NumPy（BSD-3-Clause）与 Matplotlib（Matplotlib License）。工具为 Python、NumPy、Matplotlib、unittest、网页文献检索和 verification-before-completion。阶段与验证记录见[迭代记录](docs/iterations.md)。
