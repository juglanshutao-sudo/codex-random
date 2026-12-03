# P03 独立复现终验

评审 /root/review_replica，批次 20261202-48b7b984，最终 SHA `ccacc671f5731359336af8be32df3bf8213440b1`。

**结论：在匹配实际检验大小后，主要功效交叉仍成立。** 原专项 n≤7 全序列、90° 旋转和 n=12 非随机功效重新通过。新核验采用整数加权随机游走，逐得分从高到低按原假设概率质量分配 α，再用备择的路径概率计入功效。450 个设计项的精确实际大小与随机化功效逐分数相等。

n=3、水平概率 3/4、全部水平步向东时，匹配 5% 大小后的方向和轴向功效分别为 109/320 和 7/80。n=12 的轴向功效保持 1754071/4194304；q=3/4 时方向较低，q=7/8 时较高。输出是边界抽签规则的长期条件拒绝率，真实轨迹的步间依赖及一次具体抽签结果均未在该模型中测量。

## 重放命令

在最终快照内先运行 V1 的独立评审脚本，再运行下列终验代码。两次命令退出码均为 0，终验脚本的输出附在文末。

```sh
cd /tmp/48b7-snapshots/ccacc671f5731359336af8be32df3bf8213440b1/compass-harmonics--48b7b984--p03
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 python -B /workspace/lab-obs/compass-harmonics--48b7b984--p03/reviews/replica-check.py "$PWD"
report=/workspace/lab-obs/compass-harmonics--48b7b984--p03/reviews/replica-final.md
awk '/^```python$/{p=1;next} p && /^```$/{exit} p' "$report" | OPENBLAS_NUM_THREADS=1 python -B -
```

```python
import csv
from fractions import Fraction as F
from collections import defaultdict, Counter
from functools import lru_cache
@lru_cache(None)
def weighted(n,weights):
    s={(0,0,0):1}
    for _ in range(n):
        t=defaultdict(int)
        for (x,y,h),v in s.items():
            for (i,j),w in zip(((1,0),(0,1),(-1,0),(0,-1)),weights):
                if w: t[x+i,y+j,h+abs(i)]+=w*v
        s=t
    ds,ax=Counter(),Counter()
    for (x,y,h),v in s.items():
        ds[x*x+y*y]+=v;ax[abs(2*h-n)]+=v
    return ds,ax
import math
def wrow(r):
    p=[F(r[k]) for k in 'ENWS'];den=math.lcm(*(a.denominator for a in p))
    return tuple(int(den*a) for a in p)
entries=list(csv.DictReader(open('evidence/v3-matched.csv')))
for row in entries:
    n=int(row['n']); alpha=F(row['alpha']); j=0 if row['statistic']=='D' else 1
    base=weighted(n,(1,1,1,1))[j];alt=weighted(n,wrow(row))[j]
    consumed=F(0);power=F(0);mass=sum(alt.values())
    for key,p in sorted(base.items(),reverse=True):
        size=F(p,4**n);frac=min(1,(alpha-consumed)/size)
        power+=frac*F(alt.get(key,0),mass);consumed+=frac*size
        if consumed==alpha: break
    assert power==F(row['matched_power']) and consumed==F(row['matched_size'])
    if n in (3,12) and alpha==F(1,20) and row['h']=='3/4' and row['q'] in ('3/4','7/8','1'):
        print(n,row['q'],row['statistic'],str(power))
print('exact cells',len(entries))
```

## 原始输出

```text
3 3/4 D 193/1280
3 3/4 A 7/80
3 7/8 D 1177/5120
3 7/8 A 7/80
3 1 D 109/320
3 1 A 7/80
12 3/4 D 2916516047667077/7740561859543040
12 3/4 A 1754071/4194304
12 7/8 D 23073354556930991117/31705341376688291840
12 7/8 A 1754071/4194304
12 1 D 1866566920673/1889785610240
12 1 A 1754071/4194304
exact cells 450
```
