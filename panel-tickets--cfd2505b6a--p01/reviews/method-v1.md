# 方法评审 B · P01 入席机会

任务 20261202-cfd2505b6a，项目 `panel-tickets--cfd2505b6a--p01`。受审冻结提交 `322bbcee4b90b4533427a64940c73ec5be588d5f`。评审者 research_method，未参与实现。Linux x86_64，CPython 3.12.14。从指定 Git 树提取文件，在独立临时目录内运行。

## 枚举通过，证书字段核验需要补足

从六条可能的配对构造 63 个带标号非空边集，预算依次取 1 到 4。我独立生成有序票串，按排序后的票面去重，按个人最低计数、负平方和排序，再按票面序选首个解。在 252 个问题中逐项核对最优票重、主目标并列数和 CSV 最低值。共 14,208 个有序串、2,908 个不同票册，13 组修补后最低机会仍低于最优。

四种机制的可行团一致。名册上的最低概率是每位志愿者的条件机会；委员会等概率的分母 M 可以不同于另三种机制的票数 B。图上 63 图各占等重，样本覆盖全部有标签配对集。该方法不能替代连续 Leximin 或现实大规模分配。

**待修。** 默认交叉名册、B=2，正确的 maximin_books 和 swaps 均为 1。改为 99999 和 −7，并用 rounded 替换 repaired，仍通过 verify。求解器在所审范围的二级目标正确；证书持有人目前能独立查实的是边际自洽和小例的最优最低值。建议对小例独立复核并列数、二级决胜和基线生成步骤，对超限字段明示核验范围。

## 复验命令

从上述版本的项目根目录运行。代码读已冻结的原始表。

```sh
python - <<'PY'
import csv,json,itertools as I
from fractions import Fraction as F
from collections import Counter
from pathlib import Path
from panel import audit
from experiments import graph_case
from verify import verify
summary=Counter()
for r in csv.DictReader(open('evidence/graphs.csv')):
 edges=r['allowed'].split(); b=int(r['budget']); case,_=graph_case(4,int(r['mask'])); prod=audit(case,b)
 cache={}
 for seq in I.product(edges, repeat=b):
  key=tuple(sorted(seq))
  if key in cache: continue
  cs=tuple(sum(i.count(ch) for i in key) for ch in 'ABCD')
  cache[key]=(min(cs),-sum(x*x for x in cs))
 maxscore=max(cache.values()); winners=sorted(k for k,v in cache.items() if v==maxscore)
 assert len(cache)==int(r['books'])
 assert F(maxscore[0],b)==F(r['optimal'])
 assert sum(v[0]==maxscore[0] for v in cache.values())==prod['maximin_books']
 weights=tuple(winners[0].count(edge) for edge in edges)
 assert weights==tuple(prod['optimal']['weights'])
 summary['graphs']+=1; summary['books']+=len(cache); summary['ordered']+=len(edges)**b
 if F(r['repaired'])<F(r['optimal']):summary['repair_lost']+=1
print(dict(summary))
case=json.loads(Path('examples/crossing.json').read_text());row=audit(case,2);print('before',row['maximin_books'],row['swaps'])
row['maximin_books']=99999;row['swaps']=-7;row['repaired']=row['rounded'];print('tampered',verify(case,row))
PY
```
