# P04 独立方法及实现评审 · /root/p05

被审 V1 为 ac398af，冻结副本 nine-file sha256 清单全部通过。评审人未参与实现或修改 P04 工具。以下在 Python 3.12.14 执行。

## 已实测

在冻结项目目录运行 `sha256sum -c evidence/v1.sha256`、`python3 -B experiment.py /tmp/0c9-p05/p04-replay`，随后用 `cmp` 比较 census.csv、summary.json，均逐字节相同。枚举覆盖 3003 张表、784 对边际、7056 个候选格。

另写独立的参考枚举器（完整脚本附后），用 combinations_with_replacement 构造 6 个有序类别对的多重集，再按边际分组。每组额外施加一个格的已知上界或定值，选择种子 871；不使用作者的 allocations、hits 或 oracle_groups。逐组检查两张端点表属于约束可行集、准确命中数、κ（含退化），并从合法表直接分组求每一种回答的区间宽度。784 个约束例与 7056 个候选风险均匹配。

## 需要改进

- 实用问题：`{"labels":["a","b","c"],"actual":[0,0,6],"predicted":[0,0,6]}` 的正确数已确定，运行 `python3 -B run.py input.json --audit` 仍给出 9 个 best_cells。任何收费补查均为零收益。建议单独标识不必查询，同时保留原始风险用于复现统计。已发负责人。
- 研究边界：真实为 [0,1,5]、预测为 [4,1,1]，限定 c,b=1 时，查基线 b,b 的最坏宽度为 1，查 b,a（或 b,c、c,a、c,c）最坏宽度 0。单个额外格就足以打破无格约束普查的并列。这不推翻原报告，值得把差异作为定量对照。已发负责人。

## 独立参考脚本

将以下保存为 p04_check.py，运行 `python3 -B p04_check.py 项目目录`。

```python
# Independent table generation: every multiset of n labelled (r,c) pairs.
import itertools,sys,random
from collections import defaultdict,Counter
from fractions import Fraction
sys.path.insert(0,sys.argv[1])
from margin import read_case,scores,audit
groups=defaultdict(list)
for multiset in itertools.combinations_with_replacement(range(9),6):
 hist=Counter(multiset)
 table=tuple(hist[i] for i in range(9))
 key=(tuple(sum(table[3*i:3*i+3]) for i in range(3)),tuple(sum(table[j::3]) for j in range(3)))
 groups[key].append(table)
rng=random.Random(871)
seen=0
strict=None
vacuous=None
for (rr,cc),tables in sorted(groups.items()):
 # Test structural zero or positive bounds on one nonempty test cell for each marginal pair.
 idx=rng.randrange(9)
 template=rng.choice(tables)
 lo,hi = (template[idx],template[idx]) if idx%2 else (0, template[idx])
 valid=[t for t in tables if lo<=t[idx]<=hi]
 data={'labels':['a','b','c'],'actual':list(rr),'predicted':list(cc),'cells':[{'actual':'abc'[idx//3],'predicted':'abc'[idx%3],'min':lo,'max':hi}]}
 case=read_case(data)
 s=scores(case)
 trace=lambda t:sum(t[::4])
 for fld,f in [('minimum',min),('maximum',max)]:
  got=s[fld]
  expected=f(map(trace,valid))
  assert tuple(sum(got['table'],[])) in valid and got['correct']==expected
  pe=sum(a*b for a,b in zip(rr,cc))/Fraction(36)
  assert got['kappa']==(None if pe==1 else str((Fraction(expected,6)-pe)/(1-pe)))
 a=audit(case); w=[]
 for j,cand in enumerate(a['all_candidates']):
  responses=defaultdict(list)
  for t in valid:responses[t[j]].append(trace(t))
  widths={n:max(v)-min(v) for n,v in responses.items()}
  w.append(max(widths.values()))
  assert widths[cand['possible_count_at_worst']]==cand['worst_width']==w[-1]
 best=min(w)
 assert ['abc'.index(c['actual'])*3+'abc'.index(c['predicted']) for c in a['best_cells']]==[j for j in range(9) if w[j]==best]
 if strict is None and a['max_diagonal_baseline']['worst_width']>best:strict=(data,w,a['max_diagonal_baseline'])
 if vacuous is None and all(len(set(t[j] for t in valid))==1 for j in range(9)):vacuous=(data,len(a['best_cells']))
 seen+=1
print('cases',seen,'conditional risks',9*seen)
print('strict improvement', strict)
print('all cells determined but still recommends',vacuous)
```

## V2/V3 独立复验

基于 37435e3，原来应避免付费补查的 already-known 例返回 no_query_needed，recommended_cells 为空，9 个风险候选留在 all_candidates。上述独立参考脚本最后的历史打印标签针对 V1 的 best_cells；V3 的面向使用者推荐以 recommended_cells 与 action 为准。问题关闭。

重新对 784 组独立约束枚举、7,056 格复核双端运输表、κ、最优格集合和二分查询结果；同时在脚本的 `w.append(max(widths.values()))` 后面添加以下断言，验证每格可行回答区间连续且两端精确、二分取到最左侧最坏回答。所有断言通过。

```python
  assert cand['feasible_counts'] == [min(widths), max(widths)]
  assert len(widths) == max(widths) - min(widths) + 1
  assert cand['possible_count_at_worst'] == min(r for r, wid in widths.items() if wid == w[-1])
```

`python3 -B run.py examples/large.json --audit` 的四亿计数输入给出 9 个风险与 1 个推荐，最坏宽度减少 200,000,000。无约束普查的负结果仍仅在其预设总体成立。结合此处穷举与参数化运输的分段线性凸凹性，未发现当前约束范围内的剩余方法错误。方法评审通过。
