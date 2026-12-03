# 收缩矩阵的两把尺

同一批 21 个高斯样本、16 个维度、一根强尖峰。比较 OAS 与四折预测交叉验证时，100 次独立实验中有 **71 次**在换用另一种损失后改变了优劣顺序（95% Wilson 区间 61.5%–79.0%）。这套可重跑的实验让你改变维数、样本量或总体谱，检查一次翻转究竟来自哪里。

![左图展示同一路径上的两种损失；右图展示不同总体谱上强度分歧的频率](evidence/v1/comparison.png)

左图画每个强度的跨样本平均损失，除以该指标在图示强度中的最低值；为便于阅读从 α=.05 开始。圆点是“先平均、再取最小”。右图在每次实验内分别取最优强度，统计两者差至少 .10 的频率，竖线是 95% Wilson 区间。横坐标为计划比率，整数样本量见表。

## 排名翻转要付出多少损失？

在这 71 个 OAS 与 CV 排名严格翻转的强尖峰样本内，选择矩阵误差较小的方法，平均每维额外付出 **.02384 nat** 的预测损失（配对 95% 区间 .01999–.02769）。反向选择预测得分较好的方法，归一化平方矩阵损失平均增加 .09897。把其余 29 个样本也纳入分母，平均预测代价降为 .01692 nat/维。[全部方法对及条件](evidence/v4/pair_cost.csv)

![每个训练集的损失差与选择矩阵误差较小者的预测代价分布](evidence/v4/decision_cost.png)

左图每点是同一个训练集上的 CV 减 OAS，坐标轴两侧的异号差值标出翻转。右图给出按矩阵恢复目标选择后额外预测损失的经验分布，横轴 .01 内线性，其后对数刻度。青线允许从全部 21 点中事后按真值选择；橙线只比较两个已从训练数据拟合的方法，再按其真值排名选一个。两条线都用于诊断，均为经验累计比例。t₆ 条件下，矩阵代价的点和表中分位数描述已模拟的样本。

若从整条路径选错目标，本条件的平均预测代价为 .50322 nat/维，中位数 .09175，90% 分位数 1.75236。反方向的平均矩阵代价为 .09570。对相同 p、n 的高斯球形条件，100 次两项网格代价都为零。更广的 84 格中，3 格的 13 个数据集在矩阵目标下选中了奇异估计，两种网格选择的预测损失差为正无穷。[网格交叉损失](evidence/v4/grid_cost.csv) · [单次实例](evidence/v3/example.json)

以下命令可检查任意已保存的条件、重复编号（从 0 起）和具体方法对，或复算两张损失代价表与图。

```sh
python decisions.py case --archive evidence/v1 --p 16 --n 21 --spectrum spike --rep 0 --a OAS --b CV
python decisions.py report --archive evidence/v1 --out output/decision-cost
```

网格交叉代价是另一目标最优点的损失减本目标最小损失。方法对统计只对严格翻转计入损失差，同向和容差内并列贡献零；两方法分数均为无穷的样本另列计数并移出分母。两表保留单边无穷，报告扩展实数均值、经验中位数和 90% 分位数。表中以独立训练集为重复单位，合适时给出逐格 95% 近似 t 区间。存在无穷、少于两例，或 n≤p+3 且预测代价可能涉及未收缩逆矩阵时，均值区间留空。多个条件的区间均未作多重检验调整。

**t₆ 的矩阵代价仅作描述。** 一个高半径观测（长度为 R）可使协方差特征值按 R² 增长，使平方矩阵损失及部分方法间的损失差按 R⁴ 增长。t₆ 的四阶矩有限、八阶矩发散，因此对这些代价均值使用常规 t 区间缺少有限方差依据。网格和所有方法对均省略 t₆ 矩阵代价的均值区间，保留样本数、经验均值、中位数和 90% 分位数。例如球形 p=16、n=8 的 100 次网格实验里，按预测选择的矩阵代价均值为 .40415，中位数和 90% 分位数均为零。少数大损失足以主导均值。[V4 修订与测试](evidence/v4/STAGE.md) · [t₆ 样本分布图](evidence/v4/t6-decision.png)

## 跑一个自己关心的条件

在本目录运行。复现环境为 Python 3.12.14，已锁定数值库版本。首次安装可用 `python -m pip install -r requirements.txt`。

```sh
python study.py cell --spectrum spike --p 16 --n 21 --datasets 100 --out output/spike
python study.py run --profile demo --datasets 20 --out output/demo
python study.py run --profile full --datasets 100 --out output/full
python study.py summarize output/full
python -m unittest -v
OPENBLAS_NUM_THREADS=1 python controls.py
```

每个输出目录含 PNG、三张 CSV 和逐次数据。命令 `cell --help` 列出可选总体与分布。相同种子和条件的第 j 次样本在任一运行模式中相同。默认基础种子 394404；四折使用确定的行号模 4，无需再指定折种子。

## 结果与反例

| 条件 | 两个真值最优强度 | 从数据选择强度的代价 |
|---|---|---|
| 高斯，强尖峰，p=16，n=21 | 逐次最优强度的均值为 .184（矩阵）与 .510（预测）。86/100 次相差至少 .10，95% 区间 77.9%–91.5%。 | CV 相对 OAS 每维预测损失减少 .02279 nat，配对均差区间 [−.02663, −.01895]。 |
| 高斯，八维块相关，p=16，n=16 | 73/100 次相差至少 .10。 | CV 相对 OAS 每维增加 .00238 nat，区间 [.00109, .00368]。可知总体下的强度分歧不保证现实选择器获益。 |
| 高斯，球形，全部 12 格 | 1,200/1,200 次两种目标均选满收缩。 | p=16、n=8 时 CV 相对 OAS 每维增加 .00073 nat，区间 [.00005, .00142]。 |
| t₆，球形，全部 12 格 | 1,187/1,200 次最优强度相同，另 13 次推翻了球形控制的完全一致预测。 | 重尾径向波动改变样本尺度；将结果称为高斯准分数。 |

各区间以训练数据集为独立单位，逐格报告，未作多重检验校正。矩阵恢复对绝对特征值误差敏感，预测分数还惩罚低估方差后产生的大精度。不同谱和训练量决定两种惩罚何时给出不同答案。[逐条件汇总](evidence/v1/conditions.csv) · [全部方法风险](evidence/v1/method_risks.csv) · [十种成对比较](evidence/v1/pair_ranks.csv)

## 评分、训练与计算开销

取零均值已知，S=XᵀX/n，目标是训练数据的平均特征值 μ=tr(S)/p。五种估计分别用 α=0、1、Ledoit–Wolf、OAS，以及四折预测负对数似然最小的网格点。该网格为 0 到 1，间隔 .05。每个折只用训练行计算 S 与 μ，验证分数按实际行数加权。选好 α 后用全部行重新估计。每个数据集共享一次全样本 SVD，以复用五种方法的样本特征向量；CV 另需四次折内 SVD 和 84 个折内分数。

设 A=(1−α)S+αμI，总体协方差为 Σ。两种损失均越小越好。

- **矩阵恢复**取 ‖A−Σ‖²_F / ‖Σ‖²_F。
- **预测**取 [log det(A)−log det(Σ)+tr(A⁻¹Σ)−p]/(2p)，单位是每维自然对数。它是用 A 相对用 Σ 预测独立新行的期望高斯负对数似然之差。任意具有该协方差的零均值分布都给出此准分数；高斯情形下它也等于逐维 KL 散度。
- 逐样本真值最优强度在相同 21 点上分别最小化两式，仅作诊断。相同最小值取最小强度。方法排名按 rtol=1e-10、atol=1e-12 判相等，记录同向、翻转、至少一把尺并列及两个无穷。单个无穷严格劣于有限预测值。
- 从 X 的 SVD 获得特征值，避免对 XᵀX 求逆放大小量误差。n<p 时原始样本估计必然奇异，预测损失记 +∞。n≥p 时若奇异值低于机器精度阈值，则单列“数值秩亏”。在已知零均值模型，n=p 时随机矩阵几乎必然满秩；极小特征值仍能造成极端分数。高斯下 n≤p+1 的原始样本精度期望并不存在有限值；表中 n=p 的有限重复均值只能描述这批样本，中位数也一并公开。

正式网格含 60 个高斯条件及 24 个椭圆 t₆ 条件，每格 100 个独立样本矩阵。真谱迹均归一化至 p。t₆ 由高斯行乘以 √(4/χ²₆) 生成。OAS 采用 scikit-learn 省略 2/p 校正的版本。每种分布和各条件独立派生种子，同一条件内全部方法共用输入。数值结论仅覆盖固定均值、球形收缩目标、该网格和这批总体。

## 检查具体的一次实验

[evidence/v1/manifest.json](evidence/v1/manifest.json) 的 cells 数组按顺序给出第一个轴。以下代码复现第 13 格第 8 个矩阵的输入与结果。raw.npz 的 alpha、fro、score 轴为条件 × 重复 × 方法；grid_fro、grid_score、cv 最后一个轴为强度。rank 记录每次全样本 α=0 的状态。

```python
import json
import numpy as np
from shrinkage import data_seed, draw, evaluate, population
from pathlib import Path

folder = Path("evidence/v1")
manifest = json.loads((folder / "manifest.json").read_text())
i, j = 12, 7
c = manifest["cells"][i]
p, n, law, spec = (c[k] for k in ("p", "n", "law", "spectrum"))
cov = population(p, spec)
rng = data_seed(manifest["seed"], law, spec, p, n, j)
x = draw(rng, n, np.linalg.cholesky(cov), law)
alpha, fro, score, *_ = evaluate(x, cov)
with np.load(folder / "raw.npz") as saved:
    np.testing.assert_allclose(score, saved["score"][i, j])
for name, a, f, s in zip(manifest["methods"], alpha, fro, score):
    print(name, a, f, s)
```

## 研究参照

- Ledoit 和 Wolf 在二次损失下构造样本矩阵与球形目标的凸组合；这里沿用这条路径，比较同一有限样本的配对预测风险。范围限于线性单强度收缩。[论文 §2](https://perso.ens-lyon.fr/patrick.flandrin/LedoitWolf_JMA2004.pdf)
- Chen 等从高斯样本 MMSE 出发导出 OAS；这里加了满足四阶矩的 t₆ 对照，检验离开高斯假设后的排序。代码复算闭式系数并与库实现比对，具体小样本系数采用库中约定。[论文](https://arxiv.org/abs/0907.4698) · [实现约定](https://scikit-learn.org/stable/modules/generated/sklearn.covariance.oas.html)
- Donoho、Gavish 和 Johnstone 在渐近尖峰模型下为不同损失推导逐特征值收缩器；本实验借用“改变损失会改变最优估计”这一可检验问题，只研究共同的单强度路径。[论文](https://arxiv.org/abs/1311.0851)

## 版本证据

[V0 预设](PROTOCOL.md) 和 [对角预试](evidence/v0/output.json) 在运行全网格前留下。零依赖预试找到 .40 与 .15 两个最优强度。V1 加入完整网格、第三方闭式基线、逐折 Cholesky 独立复算和新样本对照。32 万条独立测试行分两种分布验证解析预测分数，两次误差都小于 .4 个标准误。训练内 CV 的独立计算最大误差 1.95×10⁻¹⁶。[控制原始结果](evidence/v1/controls.json) · [测试记录](evidence/v1/tests.txt) · [V1 源码快照](evidence/v1/source.tar.gz)

## 评审后的验证

V2 对三份外部审查逐项复算。归档汇总现在按字段名读取元数据；回归测试将 JSON 键排序并逐字节比较所有 CSV。原网格的八个原始数组、三张表和图像在修正后原样重现。[方法评审](docs/reviews/method-v1.md) · [复现评审](docs/reviews/repro-v1.md) · [文献评审](docs/reviews/literature-v1.md) · [归档复核](evidence/v2/archive-check.txt)

- **折内边界。** 主展示格 p=16、n=21 的各折训练行数为 15、16、16、16。100 次中全样本都满秩，第一折每次都因行数不足排除 α=0。四折 CV 的 α 范围 .30–.80；这个观察本身无法把排名变化归因于折内秩亏。新生成的归档逐次逐折保存结构秩亏与数值秩亏。重汇总旧归档时，缺失的折内数值秩记录留空。[84 格边界](evidence/v2/fold_boundary.csv)
- **球形高斯也有反例。** 新种子 91723，p=2、n=4 的 1,000 个球形高斯样本中，34 次两个网格最优强度不同，其中 32 次相差至少 .10。重复 22 的特征值为 .46457、3.56325，矩阵和预测分别选择 1、.9。原 12 格共 1,200 次的高斯球形结论只适用于其维数和样本量。重尾球形的 13 个反例另有逐次记录。[高斯小样本](evidence/v2/gaussian_sphere.csv) · [重尾反例](evidence/v2/t6_sphere_exceptions.csv)
- **网格精度。** 对主展示格的同一批 100 个矩阵，将评分网格细化到 .001，最优 α 均值为 .18314、.50928，83 次强度差达到 .10。主网格对应 86 次；这项补充只改变评分网格，保留原四折训练选择器。[逐次细网格核验](evidence/v2/fine_grid.csv)

V2 的独立复跑命令及阶段源码见 [V2 记录](evidence/v2/STAGE.md)。
