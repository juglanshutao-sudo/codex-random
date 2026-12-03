# 谁参与了共识值

五家实验室读到 10.0、9.8、10.1、10.1、12.4。用事先定好的评价标准差 1，最后一家对全体均值的分数为 **1.92**，对其余四家均值的分数为 **2.40**。同一读数跨过了研究设定的双侧复测阈值 2。这个可重放的实验供小型实验室间比对的组织者研究该不该安排复测，同时量化误警和漏警。

## 在自己的轮次上计算

在本目录运行。单轮评分只需要 Python 3.10+ 标准库。模拟和核验还需 NumPy，可用 `python3 -m pip install -r requirements.txt` 安装。

```sh
python3 consensus.py demo/five_labs.csv --scale 1 --threshold 2 --reference 10
```

每行输入一室一次读数，UTF-8 表头 `lab,value`，标识需唯一，至少两室。事先规定的正数尺度及外部参考值与读数同单位。去掉可选的 `--reference` 即仅输出内部共识。输出 CSV 每室按中心列出读数、中心、尺度、标准化差值、阈值与是否触阈。方法后缀 `in` 表示含自身，`out` 表示只用其余室，`external` 表示外部目标。阈值比较用未取整分数的绝对值。完整读数和输出在 [demo](demo/)，样例为构造数据。

## 实验与结果

```sh
python3 study.py --out my-study
python3 study.py --replay evidence/v1/study/noise.npy.gz --out my-replay
python3 study.py --rounds 3000 --sizes 6 15 --delta -2 --seed 51 --threshold 2.5 --out my-sensitivity
python3 verify.py
```

输出目录应为空或尚未存在。默认 20,000 个相互独立的轮次。每轮先抽 30 个独立标准正态数，取前 5、10、20、30 列形成各规模的对照。分别向前 0 家、1 家、半数向下取整、全体加入 +2.5，其余不变。对所有方法使用同组读数。外部目标取已知真值 0，尺度固定为 1。研究任务的减法和假设定义见 [预案](research/protocol.md)。

| 五室场景，逐室事件 | 含自身均值 | 留一均值 | 含自身中位数 | 留一中位数 | 外部目标 |
|---|---:|---:|---:|---:|---:|
| 无偏移室，全体正常时误警 | 2.53% | 7.44% | 4.83% | 7.90% | 4.60% |
| 偏移室，仅一室偏移时漏警 | 49.84% | 32.63% | 42.90% | 32.92% | 30.73% |
| 无偏移室，两室偏移时误警 | 13.15% | 25.38% | 11.53% | 26.27% | 4.66% |
| 偏移室，全体偏移时漏警 | 97.47% | 92.57% | 95.17% | 92.10% | 30.92% |

![不同规模下的误警率、单室偏移漏警率和全体偏移漏警率。](demo/operating-rates.png)

保留的 [rates.csv](evidence/v1/study/rates.csv) 也给出每轮至少一家无偏移室误警的几率。`rate` 为事件比例，`mcse_rounds` 是独立轮次内先平均、轮次间估计的蒙特卡洛标准误，单位是比例。图上误差线取估计值上下 1.96 个标准误。[paired.csv](evidence/v1/study/paired.csv) 用同轮同室计算留一减含自身的率差与标准误。[null_distribution.csv](evidence/v1/study/null_distribution.csv) 给零偏移的经验分位点与标准差。某组为空时省略其条件概率。

## 解析核验与限制

设 x̄ 为全体均值，x̄₋ᵢ 为删去 i 后的均值，有 xᵢ − x̄₋ᵢ = n(xᵢ − x̄)/(n−1)。全体无偏、噪声独立同方差、评价尺度等于噪声标准差时，上述两种分数的标准差分别是 √((n−1)/n) 和 √(n/(n−1))。在固定阈值下，这个比例放大了偏移与噪声。若前 k 家偏移 δ，则含自身均值分数的期望为 δᵢ−kδ/n，留一时将其乘以 n/(n−1)。结合正态两尾得到 [解析概率对照与共漂核验](evidence/v1/study/checks.csv)，92 行均满足预案误差界。中位数的实现另经逐室删除、重算中位数复核，覆盖奇偶规模和并列。

全体同加常数时，每个内部中心也同加该常数。四套内部方法给出与原轮次相同的分数，即使每家都有真实偏移也可能无人触阈。外部基准在本实验视为精确且独立。现实中其不确定度、材料均匀性、方法组效应、相关噪声和估计考核尺度均会影响结论。留一减漏警的幅度只适用于所列模型和阈值。一次实测没有真值标签，单轮命令只产生复测线索。

## 需求与参照

- IUPAC 协议 3.3.2 的决策流程先检查多峰、极端值和离散程度，再考虑稳健中心及其不确定度。本研究取普通中位数作为可核算的稳健对照；对多峰材料仍需要方法学调查，软件未实施协议的赋值程序。[Thompson、Ellison、Wood，2006](https://www.sfda.gov.sa/sites/default/files/pdfs-files/HarmonisedProtocolProficiencyTesting.pdf)
- Belli 等在“Introduction”和“Approach”指出，小于约 20 至 30 家时中心不确定度不可轻忽，观察样本标准差也会明显波动。项目据此把评价尺度与样本离散度分开，并保留精确外部对照；研究仅覆盖给定规模且假定该尺度事先已知。[Belli 等，2007](https://link.springer.com/article/10.1007/s00769-006-0247-0)
- Eurachem 指南第 7 章把赋值与能力评定标准差分别列为评分要素，第 8 章说明如何跟进可疑结果。这是让组织者将每家实验室的基准和阈值一并导出的需求来源。此工具分析单轮统计依赖，多轮跟踪、计量溯源和实践调查另需要组织者提供证据。[Brookman 与 Mann 编，第三版，2021](https://www.eurachem.org/images/stories/Guides/pdf/EPT_2021_P1_EN.pdf)

## 重现、工具与授权

完整的原始正态抽样矩阵存于 [noise.npy.gz](evidence/v1/study/noise.npy.gz)，行是独立轮次，列是室。任一已知真值场景可由该矩阵切片并加入设计中的偏移完整重建。[design.json](evidence/v1/study/design.json) 记录种子、形状、分布参数和 NumPy 版本。重放会生成与发布版本逐字节相同的四张 CSV 表。[逐版本记录](research/iterations.md) 与 [V1 测试记录](evidence/v1/tests.txt) 给出验收细节。

源码及自行生成的样例、抽样和图表按 [MIT](LICENSE) 授权。外部参照只提供引文和链接。图表可用 Python 3、matplotlib 3.6+ 及已发布数表再现：

```sh
python3 research/plot.py evidence/v1/study/rates.csv regenerated.png
```

## 匹配误警时，两种均值会点名同一批实验室

用相同数字阈值比较两种方法，会同时改变对噪声和偏移的敏感度。若保持含自身阈值 t，将留一阈值改成 tn/(n−1)，两种判定对任何固定 n 的同一轮次逐室相等；排序、ROC 和所有由这组标记统计的误警与漏警率也相同。这里的 n 须相同，混合不同规模时需分别换算。这个恒等式与噪声分布或偏移室数量无关。

五室、仅一室偏移时，两法均用 2，漏警率分别为 49.835% 与 32.625%。若用 2 和 2.5，二者都为 49.835%。若按正态全无偏情形分别校准至逐室 5% 误警，五室截点约 1.753045 和 2.191306，单室偏移漏警率均为 39.17%。在冻结的 5、10、20、30 室抽样和四种偏移组合上，两套匹配规则各做 5,200,000 对逐室触阈比较，逐个删除重算后两套各有 0 对不一致。[决策计数](evidence/v2/calibration/decisions.csv) · [同轮率差与标准误](evidence/v2/calibration/rates.csv)

```sh
python3 calibrate.py --out my-calibration
python3 verify_calibration.py
python3 decimal_regression.py
```

CSV 入口按所给十进制数构成分数，精确比较 `|score| >= threshold`，`score_fraction` 给出未舍入的分数。其余数字列最多显示 34 位有效数，数值文本各支持至多 1,000 位有效数字及绝对值至多 1,000 的十进制幂。研究规则把恰好 2 计入复测；Eurachem 指南 7.2 的通常约定是 |z|≤2 无信号，2<|z|<3 警示，|z|≥3 行动。比对研究的操作阈值应明确记录。[当前完整单轮输出](demo/scores-exact.csv) · [原问题与修复后重放](evidence/v2/decimal-replay.txt) · [Eurachem 指南](https://www.eurachem.org/images/stories/Guides/pdf/EPT_2021_P1_EN.pdf)

## 将中位数放到独立校准、留出检验中

各取 15,000 轮独立训练与检验，分别在正态、方差相同的 Laplace 和三点分布中将**训练目标**定为 5% 逐室误警。每种噪声用相同留出读数评估两种中心。五室场景的结果如下。最后一列是留一减含自身的漏警百分点差，括号为按轮配对的一个标准误。

| 噪声 | 含自身/留一中位数的留出误警 | 含自身/留一中位数的单室偏移漏警 | 漏警差（标准误） |
|---|---:|---:|---:|
| 正态 | 4.975% / 4.965% | 42.91% / 40.95% | −1.96（0.21） |
| Laplace | 5.075% / 5.104% | 39.53% / 38.71% | −0.82（0.21） |
| 三点 | 5.051% / 5.057% | 18.99% / 18.87% | −0.13（0.03） |

五室正态的 15,000 个单室偏移判定中，两种中位数有 958 次分歧。同样的比较扩大到十室，正态留一中位数的漏警率反而增加 0.593 个百分点（配对标准误 0.145 个百分点）。在本次 630 万对覆盖各场景的均值对照中，匹配规则仍全部逐室相同。读者可按所需规模查看 [原始留出率](evidence/v3/robust/holdout.csv)、[逐室分歧及率差](evidence/v3/robust/differences.csv) 和 [九组可手算的中位数分歧](evidence/v3/robust/witnesses.json)。

![以同一误警目标校准，在正态、Laplace 和离散噪声下的五室漏警率。](demo/heldout.png)

三点分布中，五室含自身中位数的临界点为 2，训练样本使用严格大于时误警 0.176%，含等号时 24.091%。用 20.172% 概率纳入边界点才得到 5% 训练目标。留一中位数的边界纳入概率为 13.854%。两种方法在同室共用同一边界随机数。该随机化仅用于研究操作特性，实测评分命令保持预定的含等号规则。留出误警随有限样本波动；报告的标准误以已训练截点为条件，未涵盖重新抽取校准样本带来的不确定度。宽度、相关性和报告格点不同的实际网络需要另行校准。[各截点与边界概率](evidence/v3/robust/cutoffs.csv) · [预案](research/v3-design.md)

```sh
python3 robust_study.py --out my-holdout
python3 robust_study.py --replay evidence/v3/robust/uniforms.npy --out my-holdout-replay
python3 verify_robust.py
python3 research/plot_robust.py evidence/v3/robust/holdout.csv my-holdout.png
python3 consensus.py demo/mattingly/meter3082.csv --scale 30
```

最后一条命令使用 NIST 流量计比对的 18 家真实实验室读数。按示意尺度 30，四种内部中心都提示复测 4、6、7 室。该轮次只能核验各中心会点名谁，实际偏移真值未知。完整原件、提取程序、实际输出及许可见 [NIST 流量计示例](demo/mattingly/README.md)。
