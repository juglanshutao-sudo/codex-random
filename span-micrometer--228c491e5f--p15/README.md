# Span Micrometer · 齿轮公法线工单

车间拿到一张外直齿渐开线齿轮图纸时，需要先确定平行测砧应跨几齿，再判断几个圆周位置的读数能否用同一齿厚偏差解释。本工具用图纸、测具和带误差界的读数生成可归档的文本或 JSON 工单。负责人为 P15；Python 3.10+，仅用标准库。

## 从图纸到工单

在本目录运行以下命令：

```sh
python3 span_micrometer.py plan examples/pinion.json
python3 span_micrometer.py inspect examples/pinion.json examples/readings.csv
python3 span_micrometer.py inspect examples/pinion.json examples/readings.csv --json > inspection.json
python3 -B -m unittest discover -s tests -v
```

示例工单 GB-30 有 30 齿，图纸变位系数 0.25，分度圆总齿厚修薄 0.10 mm。按两侧有效齿廓半径和测具量程，可用跨数为 3 至 5，推荐跨 4 齿，名义读数 10.829667 mm。示例在四个圆周位置录入六个合成读数。各行对相应跨数的名义读数求残差，因此不同跨数可以在同一报告中比较。示例标记为 SIMULATED，未接触实物、校准量具或收集检验员反馈。[图纸](examples/pinion.json) · [读数](examples/readings.csv) · [生成的工单](examples/work-order.txt)

为自己的工件复制图纸和 CSV，按图纸修改以下字段。长度全部使用毫米。CSV 的位置是可追查的标记，例如起始齿号或划线方位。测量时使用平行的盘形测砧，在未经修形的有效渐开线上对齐；围绕圆周换位取数，同一件可重复测量。

| 输入 | 含义 |
| --- | --- |
| order / instrument / data_source | 工单或图纸版本、量具标识、读数来源。来源取 simulated 或 measured |
| type / teeth / module_mm / pressure_angle_deg / profile_shift | 类型固定为 external_spur；齿数、横向模数、参考压力角（度）、名义变位系数 |
| nominal_thinning_mm | 图纸在分度圆上的**总圆弧齿厚**减量，正值表示减薄。省略为零 |
| active_radii_mm | 两侧未修形有效渐开线的共同半径区间，排除根切、倒角及齿顶修缘。省略时提供理论跨数并暂缓接触放行 |
| instrument_range_mm | 可选测具开口下、上限。省略时几何建议仅适用于量程容许的测具 |
| deviation_limits_mm | 图纸对各跨数允许的公法线偏差下、上限，可不对称。无此字段时只报告偏差 |
| inverse_thinning_mm | 逆算用的独立总修薄量上下界。已知值填写相同上下界。省略时输出不可辨识关系；名义图纸值不会自动用作实测先验 |
| CSV position / k / span_mm / bound_mm | 圆周位置、实际跨齿数、读数、各读数绝对误差界。界限由检验方给定，应已考虑量具与环境。零表示把输入当作精确值 |

## 计算与判读

令参考圆半径 r = mz/2，基圆半径 rᵦ = r cos α，inv α = tan α − α，函数内 α 使用弧度。基节 pᵦ = πm cos α。跨 k 齿的名义公法线为

```text
W₀(k) = m cos α [π(k − 1/2) + z inv α]
W(k)  = W₀(k) + 2mx sin α − t cos α
```

这里 t 是参考齿厚的总修薄量。相邻跨数名义值相差一个基节。理想对称放置时，公切线中点到轮心距离为 rᵦ，从中点沿切线移动 W/2 得到接触半径 hypot(rᵦ, W/2)。算法对半径和测具开口区间反求可用整数跨数，在其中选取最接近分度圆接触切长的跨数。现场还应检查两侧接触和测砧可达性，软件没有测砧或装夹实体模型。

每行读数 y 的残差为 y − W(k)。只有当名义接触、读数区间两端的接触均落在已知可用区时，该行才进入公差判断和反推。读数区间全部落在闭合公差带内、完全越界、跨越边界分别返回 within-limits、outside-limits、straddles-limit。完成计算返回 0，输入或文件错误返回 2。0 表示报告已生成；工件处理应查看逐行结论。

对每行，从 y ± u 中减去 W₀(k)，得到共同偏移 q 的区间。各行交集为空说明单一均匀齿厚和所给误差界无法同时解释数据。交集存在时，外部修薄界可将它映射为条件变位区间。无修薄界可以给出 q = 2mx sin α − t cos α 或取 t=0 的表观变位。磨损、齿距偏差、装夹误差也可能贡献残差。多测几个跨数仍只能识别同一个组合量；报告里的 mean-fit 使用等权均值，区间按逐行误差界作集合交算。

## 参照与验收

- KG Gear 第 4.1 节第 60–61 页给出跨齿公式、多位置测量建议及表 1。程序逐项对照 (z,k)=(24,3)、(30,4)、(64,8) 的四位小数。验收阈值为半个末位，即 0.00005 mm。[KG Gear 第 4.1 节原文](https://www.kggear.co.jp/en/wp-content/themes/bizvektor-global-edition/pdf/4.1_Method-of-measurement-for-Sector-span_TechnicalData_KGSTOCKGEARS.pdf)
- KHK-USA 技术文章图 1 给出基圆齿厚加 (k−1) 个基节的分解。独立探针从分度圆圆弧厚换算到基圆并累加基节，检验另一条计算路径。该文章还涉及内齿、斜齿，本工具接受外直齿渐开线齿轮。[KHK-USA 技术文章](https://khkgears.us/media/nesfeyuo/gear-solutions_khk_how-to-calculate-the-nominal-values-of-span-measurement-of-teeth-of-various-types-of-gearing.pdf)
- TBK 手册 5.4.5 写明平行测面须接触未经修形的渐开线。项目据此把有效区和量程纳入计划及每行数据的可用条件。这里使用图纸给出的有效区；TBK 还提供完整齿廓及公差计算。[TBK 工程手册](https://www.tbksoft.com/fileadmin/dokumente/tbk/etc/HTMLHandbuch/en/HTMLHandbuchch5.html)

适用条件为圆柱外齿、直齿、两侧对称的理想渐开线。计算未包含测砧接触变形、温度修正、齿轮副实际侧隙或计量校准。参照来自公开手册及文章，未运行厂商软件。验收包括三组厂家名义值、基节不变量、有限接触区、不同跨数及位置的公差处理、修薄未知与区间矛盾，以及正常 CLI 读写流程。[可执行探针](evidence/probe.py) · [测试](tests/test_span.py) · [阶段证据](evidence/stages.md)

## 复核同位置的跨数变化

同一圆周标记若测了两个不同跨数，就可以用净跨度差除以跨数差，得到局部基节的相容区间。测量时应使用一致的中心方位或记录基准。不同跨数仍会覆盖不同的齿，局部节距、齿形以及测量条件都会影响这个差值。同位置同跨数的重复读数先求区间交集；交集为空时单列重复读数冲突。每个鉴别项保留来源行号。若全工单的共同偏移交集为空，报告给出两条互斥边界的来源行号和最小缺口。

```sh
python3 span_micrometer.py inspect examples/pinion.json examples/diagnostic-readings.csv
python3 -B evidence/identifiability.py
python3 -B evidence/involute_oracle.py
```

诊断用例含三个带标记的圆周位置。A、B 两组各自的跨数差都容许名义基节，但两处的整体偏移不同。C 跨 3 至 5 齿所容许的基节为 2.970–2.974 mm，超出预期值 2.952131 mm。检验员据此可以复查 C 的跨数、所跨齿面和读数。该诊断比较数据相容性，原因仍需实物排查。[诊断用读数](examples/diagnostic-readings.csv) · [生成报告](evidence/v3-diagnostic.txt)

同一组六个合成读数对应 q = 0.076374–0.078374 mm。修薄无外部约束时只能列出参数关系；修薄范围 0–0.2 mm 时，x 可在 0.111651–0.389323 之间；修薄固定为 0.1 mm 后，x 范围缩至 0.249025–0.251949。所有区间均以给定误差界和均匀齿厚模型为条件。[三种条件的实跑结果](evidence/v3-inverse.txt)

[本批来源与使用条件](../_lab/batches/20261201-228c491e5f/sources.md) · [独立审查](reviews/README.md)
