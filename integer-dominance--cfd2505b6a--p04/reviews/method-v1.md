# 方法评审 B · P04 两种资源的一席

任务 20261202-cfd2505b6a，项目 `integer-dominance--cfd2505b6a--p04`。受审冻结提交 `f01163234e9e0749b0d0cd578fb9592a8dd34cac`。评审者 research_method，未参与实现。Linux x86_64，CPython 3.12.14。从指定 Git 树提取文件，在独立临时目录内运行。

## 全格点核对通过，建议补充粒度非单调例

我从 (0,0) 出发反复加入一件 A 或 B，在两维剩余容量允许时保留新状态。可行集合向下闭合，增加作业的遍历恰好覆盖全部格点，可用来核验分列上界截断。对 8×8 输入的 4,096 行重算可行点数、按主导份额公平的所有并列解数、绝对件数上界。观察 AB 在第二份额落后 1,172 次，双方都能至少获一件时落后 0 次；先决序改变分值 2,344 次，AB 件数低于最大值 828 次，符合原始数据。

容量归一后的主导份额、CPU 份额和按件数基线有共同到达、容量、先决输入。允许预留与切分的策略给出离线上界；其中连续公平上界不能代表在线整件策略空闲量的全部可收回部分。研究对比的是单池、无回收、两等权饱和租户，与含生命周期、队列和机器放置的系统有明确差距。

**建议。** 原始 coarse 的同一容量和作业形状下，K 从 8 增至 12 时，整数最优最低份额从 35/52 降到 2/3，降了 1/156；K=16 和 24 则保住 K=8 的值。旧件可复制为整数个新片的整倍细分才保证旧可行分配保留。图及正文可以用上述现有数据明示这一边界。

## 复验命令

从上述版本的项目根目录运行。代码读已冻结的原始表。

```sh
python - <<'PY'
from fractions import Fraction as F
from itertools import product
import csv
from collections import Counter
n=Counter()
for r in csv.DictReader(open('evidence/v1/grid.csv')):
 ax,ay,bx,by=map(int,[r[i] for i in ('a_cpu','a_memory','b_cpu','b_memory')]);a,b=(ax,ay),(bx,by);w=(max(a),max(b)); states={(0,0)}; work=list(states)
 for i,j in work:
  for t in [(i+1,j),(i,j+1)]:
   x,y=t
   if x*ax+y*bx<=8 and x*ay+y*by<=8 and t not in states:states.add(t);work.append(t)
 score=lambda t:tuple(sorted(x*y for x,y in zip(t,w)))
 best=max(map(score,states));ab=(int(r['ab_a']),int(r['ab_b'])); ba=(int(r['ba_a']),int(r['ba_b']))
 assert ab in states and ba in states and len(states)==int(r['feasible'])
 opt=[t for t in states if score(t)==best]; assert len(opt)==int(r['fair_ties'])
 n['all']+=1;n['min_lost']+=score(ab)[0]<best[0];n['second_lost']+=score(ab)[1]<best[1] and score(ab)[0]==best[0];n['lose_while_both_fit']+=score(ab)!=best and (1,1) in states
 n['throughput_gap']+=sum(ab)<max(map(sum,states));n['score_depends_on_order']+=score(ab)!=score(ba)
print(dict(n))
for k in (8,12,16,24):
 pts=[(i,j) for i in range(3*k+1) for j in range(3*k+1) if 5*i+j<=13*k and 2*i+4*j<=11*k]
 best=max(min(F(5*i,13*k),F(4*j,11*k)) for i,j in pts)
 print(k,best)
PY
```
