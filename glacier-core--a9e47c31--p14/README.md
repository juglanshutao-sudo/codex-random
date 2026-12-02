# Glacier Core · 读取粒雪柱的年代

从深度 2 m 切到 4 m，样品里有哪几年的雪，各占多少质量？输入逐年积累、初雪密度和压密速率，本工具生成模拟的分层年龄—深度记录、年度收支和剖面图。适用于课堂演示、表格核算和检验取样边界。示例是虚构的 Drift Ridge 站点，包含 2001–2024 年和一个没有积累的年份。

![年末模拟剖面，左图显示分层年龄，右图显示层平均密度](examples/drift-ridge/profile.svg)

## 运行

在此目录使用 Python 3.10+。取样命令只需标准库，绘图依赖 Matplotlib。以下命令生成新目录，再取样。标准输出可重定向为 CSV。

```sh
python -m pip install -r requirements.txt
python core.py run examples/drift-ridge.csv --out my-drift-ridge
python core.py sample examples/drift-ridge.csv 2 4
python core.py sample examples/drift-ridge.csv 8.6 9.1 > hiatus-section.csv
python -m unittest discover -s tests -v
```

24 年沉积了 7,420 kg/m²。最终有 23 层，总深度 15.1559 m。2–4 m 样品穿过 2022、2021 和 2020 年，含量依次约为 300.32、330.00、121.26 kg/m²。8.6–9.1 m 切过 2013 年的沉积间断，输出中每行是一段有物质的时间。

### 改变压密速率，追踪同一年层

```sh
python compare.py examples/drift-ridge.csv 2014 --scale 0 0.5 1 2
```

这个反事实实验把所有年度的 k 同乘一个系数，保留各年的雪量与初雪密度。读取 [2014 年层的比较表](evidence/rate-sensitivity.csv) 可追踪年层顶界、底界、密度和质量。把系数从 0 调至 2，2014 年层顶界从 10.389 m 移至 6.835 m，层质量各为 340 kg/m²。系数为 1 时重现标准剖面。系数组合描述假设的强弱，不能视作现场模型参数的置信区间。

### 输入

[示例 CSV](examples/drift-ridge.csv) 每行代表一个完整年度，必须按时间连续递增。若已知全年积累为零，显式填写 0；若观测缺失，需先决定如何估计该年，并标明来源。字段可换序。

| 字段 | 单位 | 解释 |
| --- | --- | --- |
| year | 年 | 整数年份；共同年龄零点位于最后一行年度结束时 |
| accumulation_m_we | m w.e. | 年保留水当量，须大于或等于零 |
| fresh_density_kg_m3 | kg/m³ | 沉积时密度，大于零且至多 917 |
| k_per_year | yr⁻¹ | 该年度对整柱施加的非负孔隙松弛系数 |

### 结果

- [age-depth.csv](examples/drift-ridge/age-depth.csv) 按深度递增列出年层，给出上下界（m）、年龄区间（yr）、平均密度、质量（kg/m²）及沉积水当量（m）。零沉积的年份没有深度厚度。
- [annual-budget.csv](examples/drift-ridge/annual-budget.csv) 按年份给出新增质量、累计质量、新雪厚度、全年压缩量、剩余孔隙高度和年末柱高。年末柱高等于上年柱高加新雪厚度，再减压缩量。
- [profile.svg](examples/drift-ridge/profile.svg) 可以放大或用于教学投影。图中垂直坐标是向下为正的深度，两图使用共同刻度。
- `sample` 接受一个具有正长度且处于柱内的区间，结果可导入电子表格。区间恰好结束于层界时，下方层对该样品的质量贡献为零。层内年龄按厚度线性插值，给出取样位置处的上下限；输入只具有年度分辨率。

## 模型和验证

面积固定为 1 m²，水和冰的参考密度分别取 1000 与 917 kg/m³。每年先把该年保留积累一次性加入，再将所有层的多余孔隙压缩一个完整年度。沉积于第 j 年的层质量为 mⱼ = 1000 Aⱼ，实冰厚度为 sⱼ = mⱼ / 917，初始孔隙高度为 pⱼ = mⱼ / ρ₀ⱼ − sⱼ。到第 N 年底，该层的厚度满足

```text
hⱼ = sⱼ + pⱼ exp(−Σ[kᵢ], i = j … N)
ρⱼ = mⱼ / hⱼ
```

逐年累加质量，同时更新全柱孔隙 P′ = (P + pⱼ) exp(−kⱼ)。最终各层自上向下独立重建，两个途径应给出同一总深度。时间与空间复杂度均为 O(年数)。当所有系数为零，层厚保持初雪厚度。当参数固定，N 年的总厚度是 N s + p Σ(qⁱ，i = 1 … N)，其中 q = exp(−k)。测试用几何级数闭式核对累计结果，并检查单层、干旱间断和整柱取样质量。

每层密度均一，时间边界为该沉积年度的起止。年初集中加入是计算压密的年度离散约定。它产生模型内的年龄界限，层内分数年份只适用于这个取样练习。固定面积、干雪、受指定速率控制的压密忽略横向应变、温度反馈、载荷依赖、消融、再冻结及气泡封闭。解释实测冰芯还需要实际密度、季节性指标及年代控制点。本项目的参考文献、实测资料的用途与差距见[工作流程依据](docs/references.md)。

本项目属于批次 20261201-a9e47c31，P14，负责人 /root/p14。重点是保持水当量与实体厚度的区别，并正确表现缺失年层。V0 最小场景及实际结果见[可运行推导](evidence/probe.py)和[数值输出](evidence/v0.txt)。

[各阶段迭代与测试证据](docs/iterations.md) · [独立评审记录](docs/review-p13.md) · [含首年、末年和中间干年的剖面](evidence/edge-years/profile.svg)
