# 容许限能涵盖多少

质量工程师手里有 60 行报告，可能是 60 个独立批，也可能是 20 个批各复测三次。要求是用 95% 的置信度给出一个至少涵盖总体 95% 的上限。若每批三次读数完全相同，同一最大值的真实达成概率只有 **64.15%**。要达到目标，还需 39 个独立批。这里的总体指随机新批中按预先约定规则取一个位置的测量值。

![两种批数下，组内相关对达成率的影响；独立批代表与混合所有行的比较](demo/attainment.png)

## 从一次审计开始

需要 Python 3.10+。在本目录执行以下命令。

```sh
python3 -m pip install -r requirements.txt
python3 wilks.py plan --batches 20 --content .95 --confidence .95
python3 wilks.py audit demo/measurements.csv --position 1 --target latent --rounding floor --step .1
python3 wilks.py audit demo/measurements.csv --position 1 --target reported --rounding floor --step .1
python3 wilks.py audit demo/duplicates.csv --position 1 --target latent --rounding floor --step .1
```

| 输入 | 独立批数 | 采用的次序（从小到大） | 上限 | 置信度下界 |
|---|---:|---:|---:|---:|
| 180 行，同一测定位次，真值目标 | 60 | 60 | 1.0 | 95.3930% |
| 同一数据，仪器报告值目标 | 60 | 60 | 0.9 | 95.3930% |
| 20 批各复测 3 次，真值目标 | 20 | 无 | 未出具 | 可用最大次序的基准为 64.1514% |

完整输出见 [真值](demo/latent.json)、[报告值](demo/reported.json) 和[批数不足](demo/shortfall.json)。示例来自已知真值的人工实验，CSV 中只保留量化后的报告。用自己的 CSV 替换即可。必需列为 `batch,position,reading`。批次和位置作为字符串识别，用十进制输入测量值，允许负数、各批不同复测次数和乱序。每个批须具有恰好一个预先约定的位置，同批同位重号、缺位、非有限值和偏离量化格的读数均返回错误。上限使用原始测量单位。

## 保证从何而来

设 B 为独立同分布的批数，每批同一预定位次取一件，连续边际为 F。不同研究组重复采样时，随机上限 U 所涵盖的总体比例是 F(U)。对第 r 小的代表值，至少涵盖 p 的事件等价于“低于真分位的代表数小于 r”。这个计数服从二项分布。程序选使 Pr{Bin(B,p) ≤ r−1} ≥ γ 的最小 r。即使使用最大值，置信度也只有 1−pᴮ，所以最低批数为 ceil(log(1−γ)/log(p))。CSV 中的 `confidence_floor` 对连续且未量化的独立样本是精确值，对含并列值或经格上边界修正的样本是保守下界。

量化格原点为零，格宽为 h。向下取整报告 y 对应 [y,y+h)，四舍五入对应 y±h/2（端点归属不影响保守性），向上取整对应 (y−h,y]。真值目标取该格上界，报告目标直接用 y。由于逐项上界保留次序上的不等式，批代表的次序统计量仍提供同样的置信度下界。整数位次应在看数之前固定。跨批漂移、按结果挑位置、仪器误差超出声明的格宽，以及按产量加权抽一件所定义的其他总体，都需要另外建模。这里的真值仅指量化前的测量值。

## 重放研究

```sh
python3 versions/v0.py
python3 study.py --out /tmp/wilks-replay --seed 20261202 --trials 12000
python3 verify.py /tmp/wilks-replay > /tmp/wilks-verification.json
python3 study.py --out /tmp/wilks-custom --design 40x2 80x3 --rho 0 .25 .75 1 --trials 12000
```

研究设定固定 p=γ=.95。B×m 设计默认取 60×1、20×3 和 60×3，相关系数 ρ 为 0、.5 和 1。每个批独立掷一次概率为 ρ 的硬币，命中时共享同一个均匀分位，否则各位置独立抽取。该机制下，任意两个位置的 Pearson 相关恰为 ρ。用同一组潜在分位变换为均匀、log(X)~N(0,.8²) 和双峰边际。双峰由 [0,1]、[2,3] 两个对称三角分布按 80/20 混合而成。对应格宽为 .1、1、.25。每个设计/相关组合有 12,000 个独立重复，三个边际和八种候选方法共享随机样本。

同一批数下，按全部行选秩、按批选秩分别和原始连续真值、格下沿、格上沿比较，并独立评估报告值目标。研究中 `batch_max_diagnostic` 是批数不足时专供反例使用的最大值。每次实验判定候选上限是否至少达到已知边际的 95% 分位。报告值总体的真分位按量化格单独计算。默认三个真分位均在格内。

| 条件 | 方法 | 达成率 | 可复核的解释 |
|---|---|---:|---|
| 20×3，ρ=0 / .5 / 1 | 以全部 60 行选最大值 | 95.73% / 86.58% / 64.43% | 完全复测时精确值为 1−.95²⁰ |
| 60×3，ρ=.5，均匀 | 全部行选秩 / 按批选秩 | 92.38% / 95.31% | 同一训练样本，批数足够 |
| 同上，格宽 .1 | 按批用格上沿 | 99.78% | 代价是比格下沿宽 .1 个测量单位 |
| 60×1，ρ=0，均匀 | 格下沿用于真值 / 格上沿用于真值 | 0% / 99.82% | 报告最大值至多 .9，真分位为 .95 |
| 同上 | 格下沿用于报告值总体 | 99.82% | 报告值总体的 95% 分位为 .9 |

[各格成功次数和精确 95% 蒙特卡洛区间](evidence/study/rates.csv) · [配对差、区间、上限宽度代价](evidence/study/pairs.csv) · [个别试验的完整潜在值](evidence/study/first_trials.csv) · [每一次试验的两个原始次序值](evidence/study/trial_orders.npz) · [种子与列定义](evidence/study/study.json)。NPZ 的键对应表中的 cell，每行是一次试验；对这项试验，两个分位足以重新生成所有方法的输出。要重建其余个体读数，使用相同 NumPy 版本、种子和脚本，每次生成 256 组。区间反映模拟抽样误差。配对差区间由两个不一致方向概率的 Clopper–Pearson 同时区间相减得到，采用 Bonferroni 调整。各表的区间是逐项区间。

## 实验判据与参照

[运行前协议](evidence/protocol.md)记录了要推翻的假设和判据。V0 用标准库计算四个极端情形。V1 用定义不同的有限二项和与闭式 CDF 回算端点情形，用精确分数穷验 99 组秩选择。V1 中 165 格解析算例的最大偏差为 1.99 个蒙特卡洛标准误，低于预定的 5 倍阈值。V2 通过批计数的概率生成函数核验了另 24 个中间相关性全部行估计，最大偏差为 1.565 个标准误。按批保证依赖批间独立的抽样机制，不能从一份 CSV 的重复次数推断。[V0 计数](evidence/v0.json) · [V1 逐格检查](evidence/v1-verification.json) · [版本记录](versions/iterations.md)

- JMP 的 Nonparametric Intervals 段给出上秩和实际置信度的二项 CDF。这提供了单侧排序和最低样本数的规格。该手册还支持多个参数分布与双侧区间，本项目专注单侧与测量记录审计。[JMP 19.2 统计细节](https://www.jmp.com/support/help/en/19.2/jmp/statistical-details-for-tolerance-intervals.shtml)
- R 的 np.order 用上尾次序和目标置信度反求样本数，明确区分含量与置信参数。本项目从给定独立批数反求最紧合格次序；最低批数只对应最大次序。[tolerance 的 np.order 手册](https://search.r-project.org/CRAN/refmans/tolerance/html/nporder.html)
- Assaad 和 Choudhary 以批间独立、批内可交换的重复测量建立渐近容许区间，讨论了等批权和等行权的区别及实际测量应用。这里的应用需求来自类似量具复测场景。预定位次法给出有限样本下界，舍弃了额外复测中可能用于提高效率的信息。[原文，第 1、5 节](https://ecs.utdallas.edu/~pkc022000/assaad_choudhary_JNPS_2013.pdf)

源码和本项目生成的数据、图使用 [MIT 许可证](LICENSE)。依赖为 Python、NumPy、SciPy 与 Matplotlib，核验过程中没有导入第三方原始测量资料。


## V2 审查回归

同样的三批读数 1、2、100，要求 p=.2、γ=.896 时，第二秩的精确置信度是 112/125，输出上限为 2。把 γ 增至 .89600000000000000000001 后需要第三秩。CLI 保留请求的十进制原文，通过整数二项概率比较候选秩及其相邻秩。计算成本随批数及十进制精度上升。

```sh
python3 -B regression.py
python3 -B wilks.py audit demo/rank-boundary.csv --position A --target latent --rounding none --content .2 --confidence .896
```

对给定阈值，记单行低于阈值的概率为 t。共享硬币模型中，每批 m 行阈下计数的概率生成函数为 G(z)=ρ[(1−t)+tzᵐ]+(1−ρ)(1−t+tz)ᵐ。独立 B 批的总计数分布是 G(z)ᴮ，累加次数小于 r 的系数即为真实达成率。三种边际和每种候选方法分别取相应的阈值。这个解析公式只适用于所设共享机制；按独立批取一个预定代表的保证允许任意批内依赖。[189 格验证](evidence/v2/verification.json) · [默认重跑指纹](evidence/v2/default-replay.json) · [回归输入输出](evidence/v2/after.json)

## V3 · 看完数据再挑位置，会损失多少置信度？

同一组 60 个独立批，每批有 3 件，批内相关系数 .5。若一道工序总选读数最低的件作为该批记录，训练集代表值变小。对将来**未经过相同筛选**的同一位置，95/95 上限的真实达成率从 95.393% 降至 78.192%。相反，总选最高件将平均上限由 .984 提高到 .992，达成率升至 99.770%。这两个规则均改变了被记录件的分布。

![事后挑位置与共同标定偏移对容许限达成率的影响](demo/v3/selection-calibration.png)

对设定的均匀边际，令 t=F(q)，B 批中第 r 个次序的达成概率记为 C(t)=Pr{Bin(B,t)<r}。事后选最低件时，每批代表在 q 以下的概率是 ρt+(1−ρ)[1−(1−t)ᵐ]，选最高件时则是 ρt+(1−ρ)tᵐ。分别代入 C 即得表中精确值。批内完全复测时，最低、最高与预定位置对每一个样本都相同。

**只有一个标定会话时，独立生产批仍可能出现共同测量误差。** 再令设备读数为 X+S，物理值 X 服从 U(0,1)，偏移 S 独立于生产，等概率取 ±.10。新标定会话设备读数的 95% 分位为 1.00。训练的 60 批各自独立标定时，设备目标达成率为 95.393%。同一台设备在一次标定中测量全部批时，每行的边际分布相同，但达成率降至 **49.910%**。在真分位 q 处，先给定 S，再对两种会话求平均，精确概率是 [C(F(q−d))+C(F(q+d))]/2。这里 d 必须是已知偏差幅度。

| 共同标定下的目标与处理 | 目标真分位 | 精确达成率 | 实测成功 / 30,000 | 点态 95% 蒙特卡洛区间 |
|---|---:|---:|---:|---:|
| 新会话设备读数 | 1.00 | 49.910% | 14,841 | 48.90%–50.04% |
| 物理真值，直接用设备上限 | .95 | 49.997% | 14,857 | 48.96%–50.09% |
| 物理真值，设备上限加已知幅度 .10 | .95 | 97.697% | 29,318 | 97.55%–97.89% |

原审计中的 latent 指量化前的测量值。V3 标定反例额外引入带偏差的设备测量和偏差之前的物理值，二者在此明确区分。只有在误差界能由测量系统另行保证时，逐项加界的修正才有上述解释。对任意未知漂移，本实验没有估计其界限。

```sh
python3 -B stress.py --out /tmp/wilks-stress
python3 -B stress_check.py /tmp/wilks-stress
python3 -B stress.py --out /tmp/wilks-edge --rho 1 --bias 0 --trials 12000
python3 -B stress.py --out /tmp/wilks-higher --batches 100 --repeats 5 --rho 0 --bias .25 --trials 12000 --seed 7017
python3 -B study.py --out /tmp/wilks-other --design 40x2 80x3 --rho .25 .75 --trials 12000
python3 -B verify.py /tmp/wilks-other
```

30,000 组默认试验的[逐次原始次序](evidence/stress/orders.npz)、[配置与列顺序](evidence/stress/settings.json)、[成功数、区间及理论值](evidence/stress/rates.csv)、[配对差](evidence/stress/pairs.csv)以及[运行前判据](evidence/stress-protocol.md)可一起复算。变参测试中，完全复测且无偏差时七组方法逐试验相同；100 批五件、第 99 秩时，选最低件的解析达成率仅 4.83×10⁻¹⁰，12,000 次模拟为 0 次。另两个 B×m 设计和两种新相关系数的 78 格 PGF 对照全部满足预先判据。[边界参数](evidence/v3/full-repeat-zero-bias/rates.csv) · [高阶次序](evidence/v3/higher-order/rates.csv) · [变参 PGF 对照](evidence/v3/custom-pgf.json)

独立于模拟器的有理数求和程序还从 NPZ 重算 7 个成功计数与 5 组配对计数。默认实验第二次运行的四个输出逐字节一致。[逐次数据复核](evidence/v3/stress-check.json) · [重放指纹](evidence/v3/default-stress-replay.json)
