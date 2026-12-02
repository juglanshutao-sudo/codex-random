# 收缩矩阵的两把尺

同一批 21 个高斯样本、16 个维度、一根强尖峰。比较 OAS 与四折预测交叉验证时，100 次独立实验中有 **71 次**在换用另一种损失后改变了优劣顺序（95% Wilson 区间 61.5%–79.0%）。这套可重跑的实验让你改变维数、样本量或总体谱，检查一次翻转究竟来自哪里。

![左图展示同一路径上的两种损失；右图展示不同总体谱上强度分歧的频率](evidence/v1/comparison.png)

左图画每个强度的跨样本平均损失，除以该指标在图示强度中的最低值；为便于阅读从 α=.05 开始。圆点是“先平均、再取最小”。右图在每次实验内分别取最优强度，统计两者差至少 .10 的频率，竖线是 95% Wilson 区间。横坐标为计划比率，整数样本量见表。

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
