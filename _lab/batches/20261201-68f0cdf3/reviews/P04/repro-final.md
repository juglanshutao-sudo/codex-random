# P04 · 时距带 · 最终冻结版复现与反例

评审人 `/root/audit_replication`，复验时间 2026-12-02 UTC，Linux/CPython 3.12.14。最终提交 `9d65659bb54d75fbe295266162dcbfe0b00fc4f6`，V1 对照 `fa7eeda8a085e7f0d13837c674fae29d6aa38921`。从 `/workspace/frozen68/final/P04/` 下的项目目录运行命令，输出写在临时目录。

**正式结论：通过。** 原 H1、H2 和标定偏置反例均可复现。新增的两方向固定种子对照，从原始传感器值独立重算后与归档逐条一致。13 项测试通过。原网格五个产物逐字节等同 V1 冻结件，最终版重建的五个主实验和三个方向实验产物均与归档逐字节相同。

```sh
python3 -B -m unittest discover -q
python3 -B run.py grid --out /tmp/rvfin68_4a
python3 -B run.py directions --out /tmp/rvfin68_4b
diff -qr evidence/grid /tmp/rvfin68_4a
diff -qr evidence/directions /tmp/rvfin68_4b
```

V1 独立审查程序复算全部 1,090 次对齐，H1 的半径 8 相对线性 MAE 降幅 86.1226%，访问 16.9271% 的单元；H2 较全窗口多 11.062211 点。再通过新增 `run.py align INPUT --method METHOD` 入口实测 96 点斜坡 `(reference,query)=(j,j+4)`。真实时钟完全同步。线性、r8、全窗口的平方代价分别为 1,536、60、60，按输出路径重算时间 MAE 分别为 0、3.875、3.875。

新增方向实验含 24 对种子/面板，每对有两个方向、各五种方法。我从每对 96 行共享参考与双查询读数独立实现动态规划，核验所有 240 次的单元数、平方代价、时间 MAE。数值误差分别低于 1e−9（平方代价）和 1e−12（MAE）。轻漂移组半径 8 的正减负差均值 −0.042516，范围 −0.168943 至 +0.112848，4 正 8 负；重漂移组均值 −0.513684，范围 −2.299546 至 +2.340562，3 正 9 负。方向会改变同一例的误差，差值符号随种子改变。在这两个给定波形条件、固定 12 种子内成立，无法据此估计真实设备方向效应的概率。

## 独立复算脚本

将以下代码保存为 `/tmp/final-P04.py`，在项目目录执行 `python3 -B /tmp/final-P04.py`。原主实验已另用同目录 [V1 审查脚本与实测记录](repro-v1.md) 回算。

```python
import csv,gzip,math
from collections import defaultdict
from statistics import fmean
def solve(x,y,r):
    n=len(x)
    D={(0,0):0.0}
    cells=0
    for i in range(1,n+1):
        for j in range(1,n+1):
            if abs(i-j)<=r:
                D[i,j]=(x[i-1]-y[j-1])**2+min(D.get(k,math.inf) for k in ((i-1,j-1),(i-1,j),(i,j-1)))
                cells+=1
    t=[[] for _ in y]
    i=j=n
    while (i,j)!=(0,0):
        t[j-1].append(i-1)
        i,j=min(((i-1,j-1),(i-1,j),(i,j-1)),key=lambda k:D.get(k,math.inf))
    return D[n,n],cells,[fmean(c) for c in t]

data=defaultdict(list)
for row in csv.DictReader(gzip.open('evidence/directions/direction-sensors.csv.gz','rt')):
    data[row['drift'],row['noise'],row['seed']].append(row)
deltas=defaultdict(list)
pairs=list(csv.DictReader(open('evidence/directions/direction-pairs.csv')))
assert len(data)==24 and len(pairs)==120
for row in pairs:
    rows=data[row['drift'],row['noise'],row['seed']]
    assert [int(o['j']) for o in rows]==list(range(96))
    x=[float(o['reference']) for o in rows]
    r={'linear':0,'r4':4,'r8':8,'r16':16,'full':95}[row['method']]
    outcomes=[]
    for side in ('pos','neg'):
        obs=[float(o['query_'+side]) for o in rows]
        truth=[float(o['truth_'+side]) for o in rows]
        cost,cells,estimate=solve(x,obs,r)
        mae=fmean(abs(a-b) for a,b in zip(truth,estimate))
        assert cells==int(row['cells_each']) and abs(cost-float(row['cost_'+side]))<1e-9
        assert abs(mae-float(row['mae_'+side]))<1e-12
        outcomes.append(mae)
    deltas[row['drift'],row['method']].append(outcomes[0]-outcomes[1])
for d in ('6','18'):
    dif=deltas[d,'r8']
    print(d,round(fmean(dif),6),min(dif),max(dif),sum(k>0 for k in dif),sum(k<0 for k in dif))
```
