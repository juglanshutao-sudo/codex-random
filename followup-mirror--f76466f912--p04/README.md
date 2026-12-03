# 随访镜面 · Follow-up Mirror

> V3 已通过独立终验。[评审与版本](../_lab/batches/20261202-f76466f912/reviews/P04/README.md) · [批次运行记录](../_lab/batches/20261202-f76466f912/clean-run/README.md) · [同批作品与启动命令](../_lab/batches/20261202-f76466f912/README.md)

**同一天先登记事件，逆 Kaplan–Meier 应用扣除原事件后的风险集。** 四人的示例中，当天风险集 4 人，2 人发生事件，1 人删失。潜在随访的生存估计从 1 降到 1/2，中位数是第 1 天。简单翻转标签只降到 3/4，观察结束仍未达中位数。本工具把两个分母和剩余观察人数放在同一张表，再展示同一边际在不同依赖结构下会发生什么。

## 五分钟复核

在本目录运行，Python 3.10+，日常使用只需标准库。

```sh
python -B mirror.py analyze examples/mixed.csv
python -B mirror.py analyze examples/prodlim.csv --json
python -B mirror.py bounds examples/equivalent.csv --horizon 8 --median 4
python -B mirror.py study --out my-study
python -B -m unittest -v
```

CSV 表头为 `time,status`。一人一行，时间是同一单位的非负整数，E 为原事件（含潜在 T=C），C 为原删失。重复行代表不同的人。分析没有左截断、分层、复发事件或权重。观察时钟需能解释为事件优先；若从连续记录先判状态再按日舍入，单靠天数不能恢复日内次序。

`analyze` 报告 X 的常规样本中位数（偶数时取中间两值均值），另列 X 的下中位数 observed_lower，再给出两条乘积曲线首次 ≤ 1/2 的时刻。NR 或 JSON null 表示观察范围内从未到达；这不是对真实中位数的数值估计。每行分别列出时刻、Y、d、c、Y−d、事件生存、校正删失生存、翻转删失生存及观察尾比例。概率以精确分数输出。中点用精确整数或半整数，JSON 保留 number；超大时钟可用 Python 的 json.loads(text, parse_float=Decimal) 读回半整数。校正因子为 (Y−d−c)/(Y−d)，翻转因子为 (Y−c)/Y；c=0 时两条曲线保持原值。附带 [4 人反例](evidence/mixed.txt) 及 [软件手册的 10 人例](evidence/manual-example.txt)。

## 复现实验

```sh
python -B mirror.py study --event early --censor extended --width 1 3 --mode independent positive negative --n 60 --reps 250 --seed 8940 --out sensitivity
```

每个边际由十个等可能秩组成，具体时间表在 [study.py](study.py)。positive 联合律由 70% 共秩和 30% 独立秩构成，negative 把共秩换成反秩。两边际完全保持；对应数值相关系数随时间映射而变。width=w 向上取整到 w 的整数倍，保留原时间单位，再由 T≤C 判定状态。每个配置的 1,000 个等权配对表示**已知总体**。有限样本有放回抽取；序号相同的重复跨场景共享随机索引，场景内逐次独立运行。

- [population.csv](evidence/study/population.csv) 按时刻列出总体的两条估计曲线、已知 G 和差。censor_risk 是 1,000 个配对在原事件退出后的人数，0 表示该处没有观测删失风险支持。
- [replicates.csv](evidence/study/replicates.csv) 保留每个配置的参数、种子、样本量、真值和五种摘要。observed 保留常规中点，observed_lower 和 oracle 使用相同的下中位数定义。空单元格是未达。oracle 是这次抽到的完整 C 的下中位数，可量化普通抽样误差。
- [summary.csv](evidence/study/summary.csv) 每种方法各计达到次数、未达率、达到时相对已知总体 C 下中位数的平均有符号误差及 Monte Carlo 标准误。nr_mcse 取二项代入估计，观察比例为 0/1 时为 0；bias_mcse 取达到样本误差的样本标准差除以达到次数平方根。结果目录用新名称可避免覆盖。

**研究结果。** 默认 24 个配置各 250 次，每次 60 人。standard/routine、单位时钟中，总体 C 的中位数为 3 且 G(3)=0.4。独立时修正值恰为 0.4，正相关时为 0.52，负相关时约为 0.144。三者的修正中位数条件偏差分别为 −0.016、+0.612、−0.524，均达到 250/250。负相关下简单翻转的条件偏差为 −0.152；它在这一配置中比修正更接近真值，尽管修正严格遵守同刻记录顺序。early/extended 正相关、单位时钟下，修正中位数只在 12/250 次可估，条件偏差 +1 只描述这 12 次。不能由单个实测观察表检验 T 与 C 独立。

在任意观察表中，事件生存乘以校正删失生存恰为剩余观察比例。这是计数代数，不证明潜在变量独立。只有在相应时间风险集有支持且潜在 T,C 独立时，估计才有总体 C 分布的解释。

## 只知道观察表时，潜在随访可以是多少？

`bounds` 对手里这批人的潜在 C 给出相容范围。无需假设 T 和 C 独立。令 k=⌈n/2⌉，潜在 C 的下中位数至少为第 k 小的 X。若已有至少 k 个原删失，上界为这些已知 C 中第 k 小的时间；否则可以任意晚。这里的范围是完整有限队列的可达值，抽样推广到总体需要额外条件。

对每个 t，G(t)=#(C>t)/n 的锐界为 [#(X>t)/n, 1−#(X≤t 且原删失)/n]。原删失固定 C=X、可取 T=X+1。原事件固定 T=X，并允许任何 C≥X。令这些人的 C 全部等于 X 即达下界。将其 C 延到所有显示时间之后，就能在这些时间同时达到上界。`--horizon` 增加一个查询时点，并据此选择足够晚的见证。没有有限上界时，命令仍输出有限见证，增加 horizon 可让见证任意晚。

对区间中任一整数 m，令每个原事件的 C=max(X,m)。此时 C<m 的人只来自较早的已知删失，少于 k 人；C≤m 的人数等于 X≤m 的人数，至少 k 人。因此第 k 小的 C 恰为 m。`--median m` 会列出这一构造，超出区间的目标会报错。给定四人观察表，逆 KM 的点估计都是 2，两种完整数据的下中位数却分别为 1 和 9；还可生成中位数为 4 的数据。[观察等价见证](evidence/bounds.txt) · [有限界示例](evidence/finite-bounds.json)

## 证据与迭代

立项假设、方法边界及文献阅览范围见[研究约定](docs/protocol.md)。[阶段记录](docs/stages.md)逐项追踪验收。可选软件对照使用 `python -B verify_scipy.py`，仅该脚本需要 SciPy ≥1.11。公开参照只作方法和数值比较。生成样本均为合成资料。
