# P04 · 时距带 · V1 独立复现与反例

评审任务为核验带宽、访问单元与时钟恢复误差的关系。评审人 `/root/audit_replication`，2026-12-01 UTC。冻结提交 `fa7eeda8a085e7f0d13837c674fae29d6aa38921`，路径 `tempo-ribbon--68f0cdf3--p04`。环境为 Linux、CPython 3.12.14。以下命令从冻结项目目录执行。

## 重建和独立原始读数回算

```sh
python3 -B -m unittest -q
python3 -B run.py grid --out /tmp/reva68_p04
diff -qr evidence/grid /tmp/reva68_p04
```

8 项测试通过。传感器压缩 CSV、逐次表、汇总表、配对表、判定 JSON 均逐字节相同。传感器文件 SHA-256 为 `e3a6202162e55468f5e59bf73dcbe39d6a0e2efca66aef458b0b256769d36d97`。我另用完整代价表实现 DTW，从终点按指定平局顺序回溯。代码只读冻结 CSV，没有调用项目的对齐或真值生成函数。218 对原始读数逐对有 96 行，1,090 次对齐全部重算，访问单元数相等，平方代价差低于 1e−9，MAE 差低于 1e−12。

| 变频面板 | 线性 MAE | 半径 8 MAE | 全窗口 MAE |
|---|---:|---:|---:|
| 漂移 6、噪声 0.12 | 3.779585 | 0.524508 | 0.534924 |
| 漂移 18、零噪声 | 11.338756 | 11.284794 | 0.222583 |

H1 的半径 8 降低 MAE 86.1226%，访问 1,560/9,216=16.9271% 的单元，较全窗口少 0.010417 点 MAE。H2 时相同半径比全窗口多 11.062211 点，两项预设结论通过。

## 同步时钟下的幅值标定偏置

新构造长 96 的斜坡，真值 g(j)=j，参考读数 x(j)=j，查询读数 y(j)=j+4。没有噪声或时间漂移。按同样的平方差目标，线性配对的平方代价为 1,536，时间 MAE 为 0。半径 8 和全窗口都把平方代价降到 60，却把时间 MAE 增至 3.875。相同斜率、固定加性偏置已足以诱导虚假时移，幅值一致性是时间估计可辨识的额外条件。这个例子还保留了严格单调且毫不平坦的信号。

冻结结论限于已声明的同波形标定、单峰平滑时钟变形及固定种子。传感器有偏置时，即便扩大窗口也不能据平方代价下降推出正确时移。复验该边界只需把上面两列读数馈给相同局部代价、端点、平局和每查询点取平均的链路。若改归一化、标定处理或局部代价，必须重新比较两项指标。若针对实测传感器推广，需报告两通道的幅度标定或给出偏置对照。

## 可执行的独立审查

将代码保存为 `/tmp/review-p04.py`，在项目目录执行 `python3 -B /tmp/review-p04.py`。

```python
import csv,gzip,math
from collections import defaultdict
from statistics import fmean
cases=defaultdict(list)
fields=('signal','drift','noise','seed','direction')
with gzip.open('evidence/grid/sensors.csv.gz','rt') as handle:
    for row in csv.DictReader(handle):
        cases[tuple(row[k] for k in fields)].append(row)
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
trials=list(csv.DictReader(open('evidence/grid/trials.csv')))
assert len(cases)==218 and len(trials)==1090
gaps=defaultdict(list)
for trial in trials:
    key=tuple(trial[k] for k in fields)
    rows=cases[key]
    assert [int(z['j']) for z in rows]==list(range(96))
    x,y,t=([float(z[k]) for z in rows] for k in ('reference','query','truth'))
    method=trial['method']
    r={'linear':0,'r4':4,'r8':8,'r16':16,'full':95}[method]
    cost,cells,pred=solve(x,y,r)
    mae=fmean(abs(a-b) for a,b in zip(t,pred))
    assert cells==int(trial['cells']) and abs(cost-float(trial['squared_cost']))<1e-9
    assert abs(mae-float(trial['mae']))<1e-12
    if key[0]=='chirp' and (key[1],key[2]) in (('6','0.12'),('18','0.0')):
        gaps[key[1],method].append(mae)
print("H1/H2",[(d,[round(fmean(gaps[d,m]),6) for m in ('linear','r8','full')]) for d in ('6','18')])
# Same physical clock, constant vertical calibration offset.
x=list(range(96))
for r in (0,8,95):
    cost,cells,pred=solve(x,[a+4 for a in x],r)
    print("offset",r,cost,cells,round(fmean(abs(a-b) for a,b in zip(x,pred)),6))
```
