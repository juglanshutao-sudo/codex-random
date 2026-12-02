# 下一抽的未知量

抽到一个此前没见过的类别，有多大可能？在附带的样例里，128 行记录只覆盖 256 个等概率类别中的 31 个。下一次独立抽样遇见新类别的真实概率为 225/256。每次观察都被抄了四遍，逐行查找“只出现一次”的类别会给出零。[样例读数](evidence/example.txt)

![各采样条件下的估计误差](evidence/errors.png)

## 复现

从本目录运行。抽样、统计与单元测试只需 Python 标准库，制图另用 Matplotlib。本批使用 Python 3.12.14、Matplotlib 3.10.8。

```sh
python unseen_mass.py sample --family uniform --n 128 --block 4
python -B -m unittest -v
python unseen_mass.py run --out /tmp/unseen-results
python sensitivity.py --out /tmp/unseen-sensitivity.csv
python plot.py /tmp/unseen-results/conditions.csv /tmp/unseen-errors.png
```

逐次原始记录保留未见类别的整数总权重、总权重、单现数、独立块数与留出命中数。可从同一行重算所有方法的误差。[逐次记录](evidence/trials.csv) · [条件汇总](evidence/conditions.csv) · [判据逐项结果](evidence/decisions.csv)

## 实验与边界

P04 负责人先用二类两抽的精确枚举校准有限样本偏差，再冻结四个 256 类分布、两档记录预算和两档块长。每个条件运行 512 次，共 8,192 条试次。零估计、Good–Turing 单现比例、按已知块边界计数及额外 128 个独立留出样本共享同一个训练集合。留出法需要额外观察；预登记中的偏差阈值用于检查模拟与理论的符合程度。[预登记](evidence/preregistration.md) · [精确枚举](evidence/unseen-v0.py)

在固定 256 行的均匀总体附加实验中，块长从 1 增到 16，平均未见质量从 0.368 升到 0.939。块长为 16 时，按独立块计数的平均绝对误差为 0.071。在固定 64 个独立块的另一组对照里，复制行只增加文件长度。结果支持在本实验的重复机制与已知边界条件下更换计数单位。实际采样中，连续相同标签也可能来自两次独立观测，需要外部记录才能识别块。[配对敏感性结果](evidence/sensitivity.csv)

## 已有工作

- Good 的频数估计建立了单现计数的经典基线，项目用它估计已观察集合之外的概率质量。[Good, 1953](https://doi.org/10.1093/biomet/40.3-4.237)
- Ben-Hamou、Boucheron 与 Ohannessian 的占据计数工作提供了独立抽样下比较估计量与真实未见质量的理论背景；本项目按固定样本量核对模拟偏差。[论文](https://arxiv.org/abs/1412.8652)
- Pananjady、Muthukumar 与 Thangaraj 区分马尔可夫依赖下的估计问题。这里的观察依赖来自确定性复制，待估量明确定义为一次外部独立抽样落入未见集合的概率。[JMLR, 2024](https://jmlr.org/papers/v25/24-0511.html)

模拟数据与代码由本项目生成。固定块实验没有估计真实序列的混合时间。研究图与误差数字的解释只涉及所列分布、预算和依赖机制。

### 当独立块只剩一个

令总体只有两类，权重为 99 与 1。每份训练数据仅抽一个独立类别并重复四行。在这个预算下，按块计数恒为 1，逐行计数恒为 0。对两种训练结果按真实出现概率加权，按块方法的平均绝对误差是 4901/5000，逐行方法为 99/5000。即使块边界已知，修正也可能显著变差。主表中的胜出结论限于预登记的八个四行块条件。

本目录未另行授权再分发原创程序及随附原创素材。外部文献和历史资料沿用各自的许可。

[独立审查、修订及可复现的验收记录](reviews/README.md)
