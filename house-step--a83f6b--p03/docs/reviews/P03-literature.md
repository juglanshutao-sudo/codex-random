# P03 · 文献、假设与结论审核

独立审稿人 literature。冻结版本 df2dae11，2026-12-01 UTC，CPython 3.12.14。读取冻结版 PROTOCOL.md、README、house.py、verify.py、v0、完整普查数据及报告；完整实验协议在 64e079c 的 V0 中已经存在，早于本次全格点数据。结论为有界总体的 H1 与 H2 均通过。并列对分配是否具有因果影响值得扩展，负责人为 P03。

- 美国人口普查局的四州例记录人口 2560、3315、995、5012 和 20 席，Hamilton 与 Webster 的示例行均为 4、6、2、8。这是算法例题。本实验允许零席，文中已区分现实制度的最低席数。[官方算例](https://www.census.gov/about/history/historical-censuses-and-surveys/census-programs-surveys/decennial-census/methods.html)
- Young 的第 5 节给出总席数改变时 Hamilton 出现 Alabama paradox 的历史例、三组例以及固定优先次序为何能保证 Webster 单调，本研究的严格最小证书是一个有限搜索结论。[2004 年 Census 研讨会原稿](https://www2.census.gov/about/history/historical-censuses-surveys/survey-census-history/decennial/fairness-in-apportionment-young.pdf#page=13)
- Janson 与 Linusson 针对特定权重给渐近概率，并指出有理比例的一般情形仍待推广。该定理适用对象与这里对格点、初始席数及固定平局顺序的有限计数不同。文中限于明确的频数和分母，合理。[The probability of the Alabama paradox](https://arxiv.org/abs/1104.2137)

```sh
python -B - <<'PY'
import csv, gzip
from collections import Counter
from itertools import permutations
from house import hamilton
counts=Counter()
for r in csv.DictReader(gzip.open('evidence/v1/transitions.csv.gz','rt')):
 counts['N']+=1
 if r['H_losers']:
  counts['H']+=1
  counts['strict']+=r['tie_before']==r['tie_after']=='strict'
 counts['W']+=bool(r['W_losers'])
print(counts,counts['strict']/counts['H'])
w=(1,4,4)
for p in permutations(range(3)):
 s=[hamilton(tuple(w[i] for i in p),h)[0] for h in (3,4)]
 print(p,[tuple(a[p.index(i)] for i in range(3)) for a in s])
PY
```

从原始行直接计数得 N=99708、H=2990、strict=1649、W=0，严格失席占 0.551505016722408，通过 1/3 门槛。独立手算 (1,3,5)，4 席的整数商 (0,1,2)、余数 (4,3,2)，5 席余数 (5,6,7)，Hamilton 从 (1,1,2) 变至 (0,2,3)，未涉及余数并列，总权重 9 小于 25。针对 Webster，更长的裁决序列以既有席位前缀起始，这也给出了独立的一般论证。

输入 (1,4,4)、3→4，六种固定优先序重放并映回原始 A/B/C 标签。ABC、ACB 得到 (1,1,1)→(0,2,2)，其余四序的第三席分配为 (0,2,1) 或 (0,1,2)，增长后均为 (0,2,2)，无人失席。两个端点中“发生并列”不同于“该次失席必须由指定平局规则产生”；协议定义的 strict 和 cutoff 保持清楚。V3 可把六固定顺序上的 0/1–5/6 失席事件分开，附独立可重放例，保持原始固定顺序 H1/H2 的分母。不同群体数量、权重分布和现实席位规则均未审核。
