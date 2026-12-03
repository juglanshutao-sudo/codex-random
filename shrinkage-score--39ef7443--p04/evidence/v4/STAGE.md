# V4 · t₆ 矩阵代价的均值区间

终审以固定其余行、只放大一个观测的方式验证了部分矩阵代价的四次方增长。在球形 p=16、n=8 的例子中，放大系数从 10、100 增至 1,000，矩阵代价除以系数四次方依次为 3.2337、3.2356、3.2356。t₆ 半径四阶矩有限，八阶矩发散。对于这类矩阵代价，有限均值无法保证均值具有通常平方根样本量的误差尺度。见[独立探针与原始结果](../../docs/reviews/method-final-probe.log)。

当前发布的 [网格成本表](grid_cost.csv) 和 [方法对成本表](pair_cost.csv) 对全部 t₆ 矩阵决策代价列出描述性统计，mean_low、mean_high 留空。这是保守处理，其中有些方法对或条件子集可能另有有限方差证明。各高斯条件以及与矩阵代价无关的预测分数沿用原先的无穷和近奇异规则。比例区间以独立数据集上的二元事件计数为基础。

24 个网格行、480 个方法对和子集行经过核验，移除了先前非空的 24 和 344 个区间。余下 136 个方法对行原本因样本不足留空。所有 3,528 行的描述性统计与逐样本成本均和 V3 一致。用 V2 全量复跑数据重建的 V4 两表和原始数组也完全匹配。[变更核验](correction.txt) · [独立输入复跑](replay.txt) · [12 项测试](tests.txt) · [源码快照](source.tar.gz)

```sh
python decisions.py report --archive evidence/v1 --out output/v4
python verify_v4.py evidence/v3 output/v4
python docs/reviews/repro-compare.py evidence/v4 output/v4
python study.py cell --law t6 --spectrum sphere --p 16 --n 8 --datasets 100 --out output/t6
python decisions.py report --archive output/t6 --out output/t6-report
OPENBLAS_NUM_THREADS=1 python -m unittest -v
```

[高斯配对损失图](decision_cost.png) · [t₆ 配对损失图](t6-decision.png)。图中每点对应观察到的训练集，累计曲线来自同一批训练集的配对预测代价。
