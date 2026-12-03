# 分箱消失的误差

面对一张落在对角线上的可靠性图，研究者可以问：这个箱子里本来有哪些方向相反的误差？本工具读取二元事件的汇总预报，输出可逐行复算的分箱抵消量。示例把两组共 200 次预报合箱，图上的菱形位于 (0.45, 0.45)，两处圆点的实测率却分别为 0.60 和 0.30。

![相同样本的两个原始频率与一个合箱结果](evidence/v2/one.png)

## 在自己的表上运行

Python 3.8 及以上标准库即可，运行时无需网络。在本目录执行，下面的命令分别展示合箱、拆箱、加权等频分箱和全套验证。每次指定新的输出目录。

```bash
python -B run.py examples/cancellation.csv --width 0.1 --reps 250 --seed 602 --out reports/coarse
python -B run.py examples/cancellation.csv --edges 0,0.45,1 --out reports/split
python -B run.py examples/cancellation.csv --quantiles 2 --out reports/by-count
python -B verify.py
```

输入是 UTF-8 CSV，表头恰含 `p,n,events` 三列。概率接受十进制或有理数字串，次数为正整数，事件数在 0 与次数之间。程序先合并等值的概率，如 `0.5` 和 `1/2`。固定边界从 0 严格递增到 1，内侧边界向右分箱，最后一箱包含 1。等宽的末箱可更短。等频默认使用 crossing 规则，用累计样本量定位每个目标秩，在达到该秩的概率层之后取相邻概率的中点。重复切点只保留一次，目标落入最后一层时不产生切点，因此输出箱数可小于请求值。

打开输出中的 `reliability.svg` 可查看原始层的观测率与箱均值。图题适用于任意输入，右下角列出发生抵消的箱数与非空箱数。空心圆的外缘在其与菱形重合时仍可见。[零抵消图](evidence/v2/zero.png)和[两箱抵消图](evidence/v2/several.png)展示另两种状态。再查看以下文件。

| 文件 | 如何读数 |
| --- | --- |
| `strata.csv` | 概率升序；`signed_events` 是观测事件数减期望事件数；`fine` 是该层对总 ECE 的贡献。 |
| `bins.csv` | 一箱一行，索引从 0 开始。左右端点、次数、事件总数、期望数、正负残差的幅值、均值、误差和抵消量均可复算。空箱均值留空，各贡献记零。 |
| `summary.json` | 实际箱边、总次数、原始 Brier 分数和三项 ECE 读数。有理数为字符串，解析时可用 `fractions.Fraction`。 |
| `null-draws.csv` | 使用 `--reps R` 时输出。每次模拟保留按 `strata.csv` 顺序排列的事件数，以及误差和抵消量。摘要含均值、经验第 5 和第 95 百分位。 |

## 等频目标能否实现

```bash
python -B run.py examples/rank-imbalance.csv --quantiles 2 --out reports/crossing
python -B run.py examples/rank-imbalance.csv --quantiles 2 --quantile-rule nearest --out reports/nearest
python -B run.py examples/single-probability.csv --quantiles 4 --quantile-rule nearest --out reports/tied
```

`nearest` 先合并相同概率，按顺序选最接近各累计目标秩的可用切点。等距时选较小累计量，并为余下每箱留出一个不同概率层。其非空箱数为请求数和不同概率数中较小者。切点只取决于概率与验证次数，观测事件数不会参与选点。`crossing` 保留 V1 的切分规则。

| 输入及规则 | 实际各箱次数 | 每箱目标 | 最大次数差 | 抵消量 | Brier |
| --- | --- | ---: | ---: | ---: | ---: |
| 49/50/1 的完全校准输入，crossing | 99、1 | 50 | 49 | 0 | 1/8 |
| 同样输入，nearest | 49、51 | 50 | 1 | 0 | 1/8 |
| 同样次数、带偏差输入，crossing | 99、1 | 50 | 49 | 1/5 | 9/40 |
| 同样次数、带偏差输入，nearest | 49、51 | 50 | 1 | 0 | 9/40 |
| 100 条预报都为 1/2，请求 4 箱 | 100；缺 3 箱 | 25 | 75 | 0 | 1/4 |

终端直接给出非空箱数、目标和各箱次数。等频输出的 `bins.csv` 增加 `count_minus_target`，所有箱均与原请求的 N/K 比较。`summary.json` 的 `quantile_balance` 给出缺少的箱数、可实现的最大箱数、最大绝对次数差，以及保持同一概率完整时能否精确等分。判断条件是所有内部累计目标均恰好出现在概率层边界。最大差也计入无法形成的箱（其次数为零）。[99/1 各箱证书](evidence/v3/crossing/bins.csv) · [49/51 各箱证书](evidence/v3/nearest/bins.csv) · [同值案例摘要](evidence/v3/tied/summary.json)

两个非空箱时，nearest 给出可行切点中最小的最大次数差。三箱及以上时，它逐个邻近累计目标。次数为 1、1、2、3、2 的五层预报请求三箱，目标为每箱 3 条；该规则给出 2、5、2，另一组固定边界可得 4、3、2。可见用户若希望全局最小化最大次数差，还需比较其他分区。[邻近规则结果](evidence/v3/greedy-three/bins.csv) · [固定边界结果](evidence/v3/manual-three/bins.csv)

## 逐箱抵消证书

第 i 层报出的概率为 pᵢ，验证 nᵢ 次，发生 kᵢ 次；全样本量 N = Σ nᵢ。令 rᵢ = kᵢ − nᵢpᵢ。箱内正残差之和记 P，负残差的绝对值之和记 M。细层贡献为 (P + M)/N，合箱后为 |P − M|/N，相减得到 2 min(P, M)/N。逐箱相加即为总抵消。原始 Brier 分数按 Σ[kᵢ(1−pᵢ)² + (nᵢ−kᵢ)pᵢ²]/N 计算。

[合箱证书](evidence/v1/coarse/bins.csv)中，第 4 箱收到 +18 与 −18 个事件的残差，两者抵消，细层 ECE 为 9/50，粗箱 ECE 为 0。[拆箱证书](evidence/v1/split/bins.csv)保留两组偏差，粗箱 ECE 升至 9/50。两种方案下原始 Brier 分数均为 1287/5000。

对相同样本，合并既有细箱后，三角不等式保证 ECE 不会上升。仅比较箱数无法应用这个结论。在[反例输入](examples/nonnested.csv)上，二等分的 ECE 为 1/20，改为三等分时 0.35 和 0.55 落入同箱，ECE 降为 0。两套切点不嵌套。

## 有限样本实验

使用固定预报概率和各层次数，令各结果独立，真实发生率恰为相应 p。此时总体校准误差为零。每次独立重做验证，样本频率波动经绝对值转化为正的观测 ECE。以下实验取 p = 1/5、2/5、3/5、4/5；粗箱在 1/2 处分割，每一行重复 400 次。

| 各层次数 | 细层 ECE 模拟均值 | 细层 ECE 理论均值 | 粗箱 ECE 模拟均值 |
| ---: | ---: | ---: | ---: |
| 10 | 0.11194 | 0.10852 | 0.08081 |
| 40 | 0.05805 | 0.05566 | 0.04023 |
| 160 | 0.02773 | 0.02801 | 0.01953 |

理论基线使用 K ~ Bin(n,p) 的精确关系 E|K−np| = 2np(1−p) Pr(Bin(n−1,p)=⌊np⌋)，并按全局 N 汇总。测试含小样本的独立穷举检验。重现原始重复样本与均值表：

```bash
python -B null_grid.py reports/grid
```

[原始重复样本](evidence/v1/null-grid/raw.csv)与[参数和均值](evidence/v1/null-grid/grid.csv)记录三个随机种子。固定数据上合箱造成的误差下降是代数恒等关系。完美校准假设下的抽样正偏是期望层面的现象，单轮样本可偏离均值。经验百分位描述该假设下重新观察数据的结果。实际数据存在时空相关、重复个体或预报选择时，需要根据采样设计建模；仅凭汇总表无法恢复这些依赖。预测概率各不相同且次数很少时，细层 ECE 会很受观测噪声影响。

## 参照与条件

- scikit-learn 的文档描述等宽、等频以及空箱对输出均值的影响。本工具在证书中保留空箱，并明确等频的同值处理约定。[calibration_curve](https://scikit-learn.org/stable/modules/generated/sklearn.calibration.calibration_curve.html)
- Dimitriadis、Gneiting 与 Jordan 展示传统可靠性图随分箱方案变化，提出基于等张回归的 CORP 可靠性图。本实验固定样本与箱边，定位被抵消的事件数。[Stable reliability diagrams for probabilistic classifiers](https://pubmed.ncbi.nlm.nih.gov/33597296/)
- ECMWF 在概率预报验证中联合讨论可靠性图和 Brier 分数。本工具同时导出两种读数，并从原始概率计算 Brier。[ECMWF 概率预报验证指南](https://confluence.ecmwf.int/spaces/FUG/pages/673551875/Section%2B12.B%2BStatistical%2BConcepts%2B-%2BProbabilistic%2BData)

库内邻作 `octave-trace--891262b57f--p02` 用 Brier 评价固定音高识别风险模型，`scoreline-workshop--deda--p16` 训练队伍预测。本项目可在无需训练模型、无需逐条展开实际观测的条件下，研究同一份预测的分组敏感性。三个参照仅用于方法对照，第三方文档、图片与代码仍受各自许可约束。此目录的实现、构造数据和图版均为本项目原创，无外部数据授权或 API 凭据要求。复现环境为 CPython 3.12.14；图版复核使用 Inkscape。阶段证据见 [实验记录](STAGES.md)。
