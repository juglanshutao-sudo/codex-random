# P04 独立复现终验

评审 /root/review_replica，批次 20261202-48b7b984，最终 SHA `9b3e22f55e10ed67e6f0bb35a42d29b3fa9e7601`。

**结论：固定名次基线的新增收益与逐时改变名次门槛的收益可以分别复现。** 原专项 46,233 条排列和 750 个即时收益单元重跑通过。进一步以完整可见历史作决策树，逐条估计所有观察期、固定接受上限及两种平手处理，在三处关键 N、k 逐格核对已存的四策略联合胜负表。

N=6、k=3 的 720 条排列中，最佳纪录、最佳固定单级、逐时等值收、逐时等值放依次命中 570、576、612、612 条。纪录和单级的单方获胜数为 102、108，单级和逐时等值收的为 36、72。N=4、k=2 的两种等值策略均赢 18/24，各有两条单方获胜；N=5、k=2 的第一层净提升为零。有限均匀无并列牌序和固定一次选择构成适用范围，数据未测量课堂教学收益。

## 重放命令

在最终快照内先运行 V1 的独立评审脚本，再运行下列终验代码。两次命令退出码均为 0，终验脚本的输出附在文末。

```sh
cd /tmp/48b7-snapshots/9b3e22f55e10ed67e6f0bb35a42d29b3fa9e7601/rank-window-stop--48b7b984--p04
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 python -B /workspace/lab-obs/rank-window-stop--48b7b984--p04/reviews/replica-check.py "$PWD"
report=/workspace/lab-obs/rank-window-stop--48b7b984--p04/reviews/replica-final.md
awk '/^```python$/{p=1;next} p && /^```$/{exit} p' "$report" | OPENBLAS_NUM_THREADS=1 python -B -
```

```python
import csv
from collections import Counter,defaultdict
from itertools import permutations,product
saved=list(csv.DictReader(open('evidence/v3/joint.csv')))
for n,k in ((4,2),(5,2),(6,3)):
    decks=list(permutations(range(1,n+1)))
    history=[]; hits=Counter(); scores=Counter()
    def outcome(d,h,s,a):
        return next((d[i] for i in range(s,n-1) if h[i]<=a),d[-1])<=k
    for d in decks:
        h=tuple(1+sum(v<d[i] for v in d[:i]) for i in range(n));history.append(h)
        for i in range(n): hits[h[:i+1]]+=int(d[i]<=k)
        for s,a in product(range(n),range(1,n+1)):
            scores[s,a]+=outcome(d,h,s,a)
    def best(choices): return min(choices,key=lambda key:(-scores[key],key))
    first=best((s,1) for s in range(n));second=best(scores)
    T,W={},{}; children=Counter()
    for h in sorted(hits,key=len,reverse=True):
        wait=children[h];now=hits[h]
        T[h]=len(h)==n or now>=wait;W[h]=len(h)==n or now>wait
        children[h[:-1]]+=max(now,wait)
    joint=Counter()
    for d,h in zip(decks,history):
        success=lambda rule: next(d[i] for i in range(n) if rule[h[:i+1]])<=k
        joint[outcome(d,h,*first),outcome(d,h,*second),success(T),success(W)]+=1
    for row in saved:
        if (int(row['n']),int(row['k']))!=(n,k): continue
        states=tuple(map(int,[row[f] for f in ('record','single','optimal_take','optimal_wait')]))
        assert joint[states]==int(row['count'])
    totals=[sum(ct for key,ct in joint.items() if key[i]) for i in range(4)]
    pair=lambda a,b:[sum(ct for key,ct in joint.items() if key[a]==u and key[b]==v) for u,v in [(1,0),(0,1)]]
    print(n,k,first,second,totals,'record/single',pair(0,1),'single/take',pair(1,2),'take/wait',pair(2,3))
```

## 原始输出

```text
4 2 (1, 1) (1, 1) [18, 18, 18, 18] record/single [0, 0] single/take [2, 2] take/wait [2, 2]
5 2 (1, 1) (1, 1) [82, 82, 84, 84] record/single [0, 0] single/take [4, 6] take/wait [16, 16]
6 3 (1, 1) (3, 2) [570, 576, 612, 612] record/single [102, 108] single/take [36, 72] take/wait [24, 24]
```
