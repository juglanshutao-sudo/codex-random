# P02 方法与实现独立审查

审查任务 `/root/methods`，作者 `/root/p02`。检查冻结 V1 `f9dd14b0b37ff536e1c4e68d0df5075ebf8746e2`。按批次 proposals.json P02 和 protocol.md 核查完成边界、费用时间、独立重抽、三种预设策略、固定截断先知、输赢与并列。注册方法与结果通过。

在冻结目录运行 `python3 -B -m unittest -v`，6 项通过。另行执行 `python3 -B /tmp/review-60-methods-p02/oracle.py /workspace/review60/V1-P02`。下附脚本读取随附 PMF 与结果文件，不调用 restart.py，用递归逐个枚举首次抽到的时长并对后续子问题记忆化。递归 Luby 前缀使用整段复制构造。全部 660 格的三种概率、最优固定值及完整并列截断集合精确一致。Luby 对持续执行在双峰分布胜 66 / 平 88 / 负 66；确定时长平 66 / 负 154；截断几何平 31 / 负 189。单个截止期内计费统一，恰到段末能完成，超时后的开销会压缩最后时段。c=8 和 c=9 的 D=12 交叉均与注册算例相符。

**P02-M01 · 范围说明，非阻断。** 独立构造时长 1、3、6 的 PMF，质量分别为 1/4、1/2、1/4。D=5、c=0 时全部固定截断的最大成功率为 13/16。允许切换截断时，先给 3 步，再给 1 和 1 步，失败质量为 (1/4)(3/4)²，成功率 55/64。独立穷举所有剩余期限和首段长度亦得 55/64。作者已正确限定 fixed_oracle 的范围；如展示更广策略，可用该例证明两类上界的区别。注册表只处理有限支持 IID 任务及整数墙钟。对真实运行时间没有外推依据。

以下独立脚本保存为上列 `oracle.py` 可重放。

```python
from collections import Counter
from fractions import Fraction as F
from functools import lru_cache
from itertools import combinations
from pathlib import Path
import csv, sys

root=Path(sys.argv[1]); seq=[1]
while len(seq)<64: seq=seq+seq+[2*seq[-1]]
def score(pmf, d, c, caps):
    @lru_cache(None)
    def branch(left,i):
        if left<=0 or i==len(caps): return F(0)
        work=min(left,caps[i])
        return sum(p*(1 if runtime<=work else branch(left-work-c,i+1)) for runtime,p in pmf)
    return branch(d,0)
with (root/'evidence/grid.csv').open() as f: rows=list(csv.DictReader(f))
pmfs={}
for path in (root/'examples').glob('*.csv'):
    with path.open() as f: pmfs[path.stem]=[(int(q['time']),F(q['probability'])) for q in csv.DictReader(f)]
counts=Counter()
for q in rows:
    d,c=int(q['deadline']),int(q['cost']); pmf=pmfs[q['distribution']]
    scores=[score(pmf,d,c,caps) for caps in [[d],[4]*d,[2*x for x in seq]]]
    fixed=[score(pmf,d,c,[h]*d) for h in range(1,d+1)]
    assert scores==[F(q[k]) for k in ['never','fixed','luby']]
    assert max(fixed)==F(q['fixed_oracle'])
    assert [i+1 for i,v in enumerate(fixed) if v==max(fixed)]==list(map(int,q['best_cuts'].split('|')))
    counts[q['distribution'], 'win' if scores[-1]>scores[0] else 'loss' if scores[-1]<scores[0] else 'tie']+=1
print('verified rows',len(rows), sorted(counts.items()))
for ts in combinations(range(1,12),3):
    pmf=list(zip(ts,[F(1,4),F(1,2),F(1,4)]))
    for d in range(4,13):
        for c in range(3):
            @lru_cache(None)
            def best(n):
                if n<=0: return F(0),[]
                return max((sum(p*(1 if t<=h else best(n-h-c)[0]) for t,p in pmf), [h]+best(n-h-c)[1]) for h in range(1,n+1))
            fixed=max(score(pmf,d,c,[h]*d) for h in range(1,d+1))
            if best(d)[0]>fixed:
                print('off-grid PMF',pmf,'D,c',d,c,'fixed',fixed,'best varying',best(d)); sys.exit()
```

## V3 最终方法复验

评审 `/root/methods`，冻结 SHA `6ca00731ab957e5ca378eddf99b4207e6e24031c`。**通过；P02-M01 已实测纳入补充研究。** 在冻结目录运行 `python3 -B -m unittest -v`，11 项通过，包括 4,801 位分母。以该目录作为上节 oracle.py 的参数，原 660 格及固定并列集再次全部复现。实跑 `python3 -B oracle.py case examples/mixed.csv --deadline 5 --cost 0` 得固定 13/16、可变 55/64；返回 [1,1,3]，与初评的 [3,1,1] 在独立重抽下有相同失败乘积。实跑 `python3 -B oracle.py case examples/mixed_cost.csv --deadline 6 --cost 1` 得 3/4、7/9，实际付费两次。

补充算法以支撑点缩短 Bellman 搜索。审查独立利用截断排列的乘积对称性，枚举非降整数分段并逐一扣除段间费用，覆盖填满期限的全部多重集。任一有末尾空时的安排可延长最后一段，成功率只会保持或增加。用下列脚本检查 1,100 格的全局最优值和程序返回方案的墙钟可行性及实际成功率。原三个分布均无严格改进，mixed 和 mixed_cost 各恰有一格改善。结论限于已知 IID 分布和硬期限。运行命令为 `python3 -B /tmp/review-60-methods-p02/final.py /workspace/review60/V3-P02`。

```python
from collections import Counter
from fractions import Fraction as F
from functools import cache
from pathlib import Path
from math import prod
import csv, sys

root=Path(sys.argv[1]); examples=root/'examples'
def read(path):
    with path.open() as f:return list(csv.DictReader(f))
@cache
def parts(n,minimum,cost):
    if n<minimum:return ()
    return ((n,),)+tuple((k,)+tail for k in range(minimum,n) for tail in parts(n-k-cost,k,cost))
tables=read(root/'evidence/variable-cutoffs.csv')
probs={src.stem:[(int(r['time']),F(r['probability'])) for r in read(src)] for src in examples.glob('*.csv')}
gain=Counter()
for r in tables:
    name=r['distribution']; d=int(r['deadline']); c=int(r['cost'])
    survival=[sum((p for t,p in probs[name] if t>w),F(0)) for w in range(d+1)]
    options=parts(d,1,c)
    best=1-min(prod(survival[k] for k in op) for op in options)
    caps=tuple(map(int,r['one_optimal_schedule'].split('|')))
    assert sum(caps)+(len(caps)-1)*c<=d
    assert best==F(r['varying_best'])==1-prod(survival[k] for k in caps)
    gain[name]+=best>F(r['fixed_best'])
print('partition-oracle rows', len(tables),'strict gains',sorted(gain.items()))
```
