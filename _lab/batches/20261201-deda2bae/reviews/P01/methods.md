# P01 方法与实现独立评审

2026-12-01 UTC，评审者任务 `/root/science_methods`，角色为独立研究评审乙。未参与项目实现或改动项目源码。Python 3.12.14。受审快照 V1，提交 `bca22cd49d17c11ac9da0f1b8fe5354dbeb9eee3`，仓库 tree `95bbe99672d86b2d1fc66d5aab94d573cce5d5c3`，随快照 diff.patch 的 SHA-256 为 `6eb5083e6a3ac615b536045e7ef629d679cc618871e481b19444c81ec6001f8c`。

通过。阅读 slewbound.py、experiment.py、probe.py、test_slewbound.py、docs/method.md、docs/preregistration.md、docs/results.md 及冻结的逐案例表。三基线与区间中点共用保留后的时间戳与速率。平滑和近上限正弦的真值来自生成器原函数，分段线性真值来自原始节点。比较按同一族、种子、抖动、删点数配对；区间中点另获得登记时给定的幅值和变化速率界。其最坏误差的结论以这些外部先验为条件。

独立动态规划的状态为半单位时间网格上所有可行的半单位速率。对每个终点取最小和最大累计梯形面积，无需调用包络构造。整数端值、整数时间和 L=1 保证极值曲线的拐点在此格上。对可行样本作时间平移至 10²⁰、时间乘 5/11、速率乘 13/7 并减 6/5 后检查精确等式。240 个样例双端均相等。复算 576 个配对案例，按字节对比结果与摘要；没有出现未覆盖真值。研究能证实给定模型下的可达界，不能用于从端点校准物理变化率。无待修正的方法缺陷。

## 原始挑战与观察

在对应提交的项目目录中运行。以下命令内嵌完整输入，可在同版本项目目录直接重放。

```sh
PYTHONPATH=. python -B - <<'PY'
import csv, io, subprocess, sys, random
from fractions import Fraction as Q
from pathlib import Path
from slewbound import solve
rng = random.Random(20261201)
def dynamic(ts, ys):
    obs = {2*(t-ts[0]):2*y for t,y in zip(ts,ys)}
    dp = {2*ys[0]:(0,0)}
    for t in range(1,2*(ts[-1]-ts[0])+1):
        nxt = {}
        for y,(lo,hi) in dp.items():
            for z in (y-1,y,y+1):
                if -4<=z<=6 and z==obs.get(t,z):
                    old=nxt.get(z,(float('inf'),-float('inf')))
                    nxt[z]=(min(old[0],lo+y+z),max(old[1],hi+y+z))
        dp=nxt
    return tuple(Q(v,8) for v in dp[2*ys[-1]])
for _ in range(240):
    ts=[rng.randint(-12,12)]
    ys=[rng.randint(-2,3)]
    for i in range(rng.randint(1,7)):
        h=rng.randint(1,4)
        ts.append(ts[-1]+h)
        ys.append(rng.randint(max(-2,ys[-1]-h), min(3,ys[-1]+h)))
    expected=dynamic(ts,ys)
    sx=Q(5,11); sy=Q(13,7); tx=10**20; ty=-Q(6,5)
    pts=[(sx*t+tx,sy*y+ty) for t,y in zip(ts,ys)]
    got=solve(pts,-2*sy+ty,3*sy+ty,sy/sx)
    assert tuple(got[k] for k in ('lower','upper'))==tuple(sx*(sy*v+ty*(ts[-1]-ts[0])) for v in expected)
print('240/240 integer-lattice extrema matched after rational scaling and large clock translation')
rows=list(csv.DictReader(open('evidence/runs.csv')))
print('frozen cases',len(rows),'distinct paired cells',len({(r['family'],r['seed'],r['jitter'],r['removed']) for r in rows}))
PY
```

原始标准输出如下，挑战脚本返回 0。

```text
240/240 integer-lattice extrema matched after rational scaling and large clock translation
frozen cases 576 distinct paired cells 576
```

## 冻结证据重跑命令与输出

临时目录位于本机，重放时可使用其他可写目录。

```sh
python -B experiment.py --out /tmp/deda-methods/replay01 > /tmp/deda-methods/summary01
cmp evidence/runs.csv /tmp/deda-methods/replay01/runs.csv
cmp evidence/summary.json /tmp/deda-methods/replay01/summary.json
wc -l /tmp/deda-methods/replay01/runs.csv
# 577 /tmp/deda-methods/replay01/runs.csv；两次 cmp 均 exit 0
```
