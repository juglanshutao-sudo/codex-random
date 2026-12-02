# 独立评审 A · V1 识别假设与研究对照

评审人 `/root/research_context`，2026-12-02。冻结版本 `c7e6cf739a56a9d19db99e0690ee349e15b4fd8e`。决定：保留双向主实验和不可识别反例，压力场景的训练与部署机制须写清楚。

## 文献与识别条件

Anupindi、Dada、Gupta 研究缺货商品销量受限、在售商品销量因转购增高，用售货机数据比较已知及未观测售罄时刻的信息条件。Kök、Fisher 把替代需求估计接到多品组合与库存决策，并在超市应用。Vulcano、van Ryzin、Ratliff 由可选集合和成交记录用 EM 估计首选需求。这些一级资料表明“销量不等于首选需求”及“估计后作配置”已有文献基础。实验的独立贡献是两个自由方向转购率的简化矩条件、整数最优配置反例，以及服务率和成本的联合展示。[Anupindi 等](https://doi.org/10.1287/mksc.17.4.406) · [Kök、Fisher](https://doi.org/10.1287/opre.1070.0409) · [Vulcano 等作者论文](https://business.columbia.edu/sites/default/files-efs/pubfiles/5397/vanRyzin_Estimating.pdf)

仓内 Stockout Lens 和 Shelf Shadow 各自从单品删失记录估计分位数或均值；这里同时估计两个缺货方向，改变其中一个可导致不同的容量分配。在同一客流下对照订单，拟合窗不能见到留出顾客的意愿。两方向置信区间均高于零构成可推翻的联合判据。稳定首选是识别假设：同样的 A-only 成交率 0.505、B-only 成交率 0.755，也可由各状态中的基础首选概率恰等于这些数且无人改购产生。

## 复验与需修订处

运行 `python -B study.py fit examples/sales.csv` 得到两方向 0.94897959、0.05172414，配置 (0,8)，销量法选 (4,4)。运行 `python -B witness.py` 得到双品成交概率同为 (0.49,0.29) 的两个世界，严格最优分别为 (0,8)、(7,1)，与次优成本差 0.00042585、0.03783615。

```sh
python -B - <<'PY'
from collections import defaultdict
import csv,statistics
rows=defaultdict(dict)
for r in csv.DictReader(open('evidence/replicates.csv')):
    rows[r['regime'],r['rep']][r['method']]=float(r['cost'])
for regime in sorted({g for g,i in rows}):
    x=[v['naive']-v['exposure'] for (g,i),v in rows.items() if g==regime and 'exposure' in v]
    print(regime,len(x),round(statistics.fmean(x),6) if x else None)
PY
```

输出 A_to_B 40 次 +0.336883，B_to_A 40 次 +0.161696，both_only 0 次，confounded 40 次 −7.943779，no_switch 40 次 −0.010425，rare_B_only 32 次 +0.874328。稀疏组的配对算法保留相同重复编号，合适。

**压力场景解释，中等。** `study.py:train` 只在训练用 `training_primary_by_state` 改变不同在售状态下的首选概率；`run` 对留出到达统一调用 `draw(rng, truth)`。即使订单导致先后售罄，每次重复中的各订单依然共享不随在售状态改变的潜在客流。−7.943779 测量“有状态偏差的训练资料用于稳定需求部署”的后果。V3 验收：在图表和解释中明确训练与留出的不同生成律，不把这项损失推及留出时也会随在售组合改变偏好的买家。对文献中日常交易的未知客流、未知售罄时刻和多品替代仍无实证比较。
