# 截面里的球

从一叠圆形剖面估计三维球群中大球的**数量比例**。给定材料内两种已知球半径，输入每个剖面的半径，命令行报告只按圆大小分类、单独修正两种取样效应、联合修正的结果。它面向希望亲手检查随机平面取样偏差的材料显微定量学习者和研究人员。

[冻结的研究方案](PROTOCOL.md) · [逐组统计](evidence/study/metrics.csv) · [逐次原始计数与估计](evidence/study/repetitions.csv) · [作者阶段记录](HISTORY.md)

![两种真实大球占比下，四种估计的误差随半径比变化。每点为200个种子，每次800个剖面。](evidence/rmse.png)

## 试算现成截面

在项目目录内使用 Python 3.12（实测 3.12.14，计算与测试仅用标准库）。已有 CSV 的单位可任选，小球半径、大球半径和剖面半径必须相同。该 CSV 的两个额外列记录模拟真值和候选序号，推断只读 `profile_radius`。

```sh
python3 -B spheres.py infer evidence/profiles.csv --small 1 --large 2
```

示例的 800 个剖面中有 291 个半径严格大于 1。直接计数得 36.375%；修正球心离平面越远、剖面越小的效应后，估计截中球群有 42.00% 大球；再修正大球较容易被截中的效应，估计三维球群中有 26.58% 大球。该次合成的母群设定为 25%。名义 95% Wilson 变换区间为 23.64%–29.80%，等尾 Clopper–Pearson 变换区间为 23.57%–29.85%，以独立、理想剖面和已知半径为条件。[当前推断输出](evidence/intervals-example.json)

输入自己的 CSV 时，每行代表一个剖面，必需表头为 `profile_radius`。允许 UTF-8 BOM。数值应有限且属于 [0,b]；边界等于 a 算入非尾部，等于 b 算入尾部。空样本、等半径、无效数值会报错。模型不含像素取整和厚片投影。

## 重放与运行实验

```sh
python3 -B spheres.py simulate --small 1 --large 2 --fraction .25 --n 800 --seed 109000 --path centers --out replay.csv
python3 -B spheres.py infer replay.csv --small 1 --large 2
python3 -B spheres.py study --out replay-study
python3 -B -m unittest -v
```

模拟器以接受剖面数为停止条件。换成 `--path conditional` 可直接生成已截中球的剖面；`--floor 0.75` 丢弃小于 0.75 的剖面并继续抽到足量。推断命令假设理想检测，应用到这种模拟会产生系统偏差。任意正式重复可从 repetitions.csv 取 path、ratio、fraction、n、seed 五列代入 simulate，且 `--small 1 --large <ratio>`。centers 的 attempts 是候选球数，conditional 的 attempts 是候选剖面数。以新的输出目录或文件名保留先前试验。

展示图由已保存的 metrics.csv 绘制。可选安装 matplotlib（实测 3.10.8），运行 `python3 plot_results.py` 重新生成图；研究计算本身无需绘图依赖。

## 研究结果

两条独立生成路径各测 16 组、每组 200 次。用 3,200 次中心位置抽样作主实验，逐种子配对计算双校正与朴素估计的 RMSE 比。若四个预定条件中的任何一个超过 0.70，则反驳假设。四个实测值均低于阈值。[登记判定数据](evidence/study/primary.csv)

| b/a | 三维大球占比 | 每次剖面数 | 双校正 / 朴素 RMSE | 配对蒙特卡洛误差的约 95% 区间 |
|---:|---:|---:|---:|---:|
| 2 | 25% | 800 | 0.1483 | 0.1340–0.1626 |
| 2 | 50% | 800 | 0.2902 | 0.2638–0.3166 |
| 3 | 25% | 800 | 0.0686 | 0.0612–0.0760 |
| 3 | 50% | 800 | 0.1040 | 0.0943–0.1138 |

在 b/a=1.5、p=25%、n=800 时，两种偏差方向相反而近乎抵消。朴素 RMSE 为 0.0153，双校正为 0.0174。两个生成路径各 16 组的经验尾频率与解析值之间，最大绝对标准化偏差为 1.945。[分组误差及消融](evidence/study/metrics.csv) · [两个抽样器对照](evidence/study/generator_checks.csv)

**失效边界。** 当 b/a=1.000001、p=50%、n=200，200 次独立重复中有 170 次观察不到任何大于 a 的剖面。剩余 30 次的双校正原始值越界，限制后的估计只剩 0 和 1。大小粒径差非常小时，少量剖面对这个阈值统计量提供的信息很少。给纯大球时原始估计在 49.5% 重复中超过 1，限制估计平均为 0.979。小于 0.75a 的剖面漏检时（b=2a，p=25%），沿用理想模型的估计均值升至 0.355。[800 个压力试验原始结果](evidence/study/stress.csv)

## 精确风险与区间覆盖

审阅后的补充实验用二项分布枚举全部 n+1 个可能尾数。每个尾数按冻结规则求估计误差，再按其概率加权。下面的“总体”指在理想模型与给定 n 下无限次重复抽样的 RMSE。代码从众数向两端计算相邻概率比并归一化，无需随机种子。它只用 CSV 获得模拟对照，独立实现解析反演。

| b/a | 三维大球占比 | n | 样本 RMSE 比 | 总体 RMSE 比 |
|---:|---:|---:|---:|---:|
| 2 | 0.25 | 800 | 0.14828 | 0.15522 |
| 2 | 0.50 | 800 | 0.29021 | 0.28635 |
| 3 | 0.25 | 800 | 0.06857 | 0.06332 |
| 3 | 0.50 | 800 | 0.10403 | 0.10971 |
| 1.5 | 0.25 | 800 | 1.13160 | 1.12690 |
| 1.5 | 0.236068 | 800 | 无预登记模拟 | 1.11869 |

对 ρ=b/a，解 q=p 得非零的抵消配比 p*=(√(ρ²−1)−1)/(ρ−1)。其值落在 (0,1) 时朴素估计正好无偏，联合校正仍可能放大有限样本方差。最后一行使用这个解析配比。所有方法只利用严格大于 a 的尾计数，完整剖面似然可能利用更多半径信息。[完整数值与丰度扫描](evidence/exact-risk.csv)

**如何读取单份数据的区间。** infer 输出两种双侧区间。Wilson 的 95% 为名义水平，Clopper–Pearson 通过反演两个精确二项尾概率，在模型内具有至少 95% 的逐点覆盖率，会因离散计数而偏保守。每种方法都先给出尾概率的区间 observed_q_interval，再与 [0,maximum_model_q] 相交并反演为三维数量占比的 fraction。交集为空时状态为 `empty_model_intersection` 且 fraction 为 null。即使模型正确，极端样本也可能导致这种结果；应同时检查截面测量、已知半径和模型假设。有限样本无法仅凭空交集断定测量有错。

| 输入条件 | Wilson 覆盖率 | Clopper–Pearson 覆盖率 | Wilson / Clopper–Pearson 空集合概率 |
|---|---:|---:|---:|
| b/a=2，p=0.0001，n=800 | 87.061% | 99.125% | 均低于双精度可表示范围 |
| b/a=2，p=0.25，n=800 | 95.112% | 95.519% | 均约 1.0×10⁻²²⁵ |
| b/a=1.000001，p=0.5，n=200 | 86.808% | 99.093% | 0.9068% / 0.0418% |

近重合时零尾数概率达 86.808%，总体 RMSE 比为 1.00141。精确区间改善了覆盖率，这种几何条件下的点估计仍可严重退化。表中概率采用双精度计算，CSV 中极小概率可能下溢为 0，双零风险的比值留空。研究中的模拟蒙特卡洛区间和这里的单样本二项置信区间分别描述不同的不确定性。独立重算下表与输出示例可运行：

```sh
python3 -B exact_risk.py --out exact-replay.csv
cmp exact-replay.csv evidence/exact-risk.csv
python3 -B spheres.py infer evidence/profiles.csv --small 1 --large 2
```

## 输出与统计解释

- repetitions.csv 保存 group、path、rep、seed、ratio、fraction、n，以及候选数 attempts、截中大球数 large_hits 和剖面尾计数 tail_count。按 (group, path, rep) 唯一。示例完整表为 [profiles.csv](evidence/profiles.csv)。
- naive 是经验尾率 q，geometry_raw 是 q/t，size 是只逆命中偏好后的估计，dual_raw 同时逆两种效应。geometry、dual 分别为限制在 [0,1] 的相应估计；dual 为主估计。t 是大球给出大于 a 的剖面的条件概率，存为 tail_given_large。inverse_denominator 是无量纲原始反演式的分母 t−(1−a/b)q。dual_outside 记录是否 q>t。
- metrics.csv 的 bias 是估计减去生成的 p 的平均值；RMSE 是误差平方均值的平方根。bias_mcse 使用重复间样本标准差除以 √200，rmse_mcse 对均方误差取平方根做一阶传播；raw_outside_rate 始终在对应的未限制值上计算。
- primary.csv 的区间量化有限模拟重复的误差。对配对平方误差 X、Y 和 RMSE 比 r，以 r(X/mean(X)−Y/mean(Y))/2 的样本标准差除以 √200 得到标准误。单份 CSV 的 dual_wilson95 则将尾计数 Wilson 区间与模型允许范围 [0,t] 相交后单调反演；若交集为空，JSON 返回 null。模型假定的母群比例、重复模拟结果与单份数据区间各有不同含义。

## 方法、证据及范围

数学推导和冻结种子见 PROTOCOL.md。核心在于用真实球心位置的拒绝抽样检验尺寸偏采，再用独立的条件采样对照，识别粒径接近、少量样本以及漏检小圆对估计的影响。三项研究参照于 2026-12-01 核查。

1. Chan 与 Qin 拆解 Wicksell 问题的尺寸偏采与间接测量。这里用两档已知半径建立解析反演，并通过两个单效应基线量化各项影响。[Biometrika 2016, §2](https://pmc.ncbi.nlm.nih.gov/articles/PMC4890128/)
2. Thórisdóttir 与 Kiderlen 的引言给出经典随机截面的分布关系，并与穿过每个球参考点的局部立体学抽样区分。这里采用经典几何，球心相对平面均匀；两种偏差可以相互抵消的讨论直接对应上面的 b/a=1.5 例子。[研究报告，第 1 节](https://pure.au.dk/ws/files/52831602/math_csgb_2012_05.pdf)
3. Rothman 等用重建体及模拟研究切片厚度和不可见极小剖面。这里使用相同绝对剖面半径门槛做失配压力试验，原文的固定帽角测量是另一种检测机制。[PLOS ONE 2023](https://doi.org/10.1371/journal.pone.0277148)

这些数据均为合成数据。连续粒径分布、非球形颗粒、有限视场、剖面间相关性、材料制样及检测误差需要独立实测。负责人为 20261201-228c491e5f/P01-lead，类别为 F 工程与科研。

[本批来源与使用条件](../_lab/batches/20261201-228c491e5f/sources.md) · [独立审查](reviews/README.md)
