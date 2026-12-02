# P04 时距带 · 方法与实现独立评审

批次 20261201-68f0cdf3。评审任务 /root/audit_method。冻结 V1 提交 `fa7eeda8a085e7f0d13837c674fae29d6aa38921`。从该版本项目目录以 CPython 3.12.14 运行 `python -m unittest discover -v`。评审没有改动研发项目。

**判断。** 8 个自带测试均通过。先生成每对序列，两列观测作为各方法的惟一对齐输入，真值随后用于评分。各带宽共享步集、平局顺序和平方差，闭端点、同长及每个查询点等权的条件清晰。

**独立结果。** 从 sensors.csv.gz 取出 218 对输入，另按解析式重算全部真值。用完整字典 DP 和显式列举可达前驱求最小累计代价，自行回溯，重新对每个查询列的参考下标求平均。与主项目保存的两行 DP、字节方向带使用不同的存储和边界实现。全部 1,090 次对齐的访问数、累计代价、MAE 与原始 trials.csv 相符。H1 误差改善 0.861226，r8 与全带的误差差 −0.010417，访问数之比 1,560/9,216=0.169271。H2 差 11.062211。所有结论均针对给定生成器和固定配对种子。漂移方向随种子奇偶变化，方向与波形/噪声实现没有完全交叉，不能以本设计单独辨识方向的影响。

**M1（中，公开核心数值边界）。** alignment.py 对外描述为有限等长数列，validate 只要求每个值有限。但平方残差与累加也可能超出浮点可表示范围。实测 dtw 与 linear 对 ([1e200],[0.0]) 抛出未规范的 OverflowError，而对 ([1e308],[-1e308]) 则返回 squared_cost=inf。对 ([1e154]*3,[0]*3) 三项局部代价本身均有限，累加仍为 inf。后者也会混淆 DTW 中表示不可达状态的无限哨兵。建议定义明确的数值支持边界并规范两方法的错误行为；可用下例分别覆盖局部平方、减法和累加溢出。本批合成读数的幅度没有触及此问题。

```python
from alignment import dtw, linear
for method in (dtw, linear):
    for x, y in [([1e200], [0.0]), ([1e308], [-1e308]), ([1e154] * 3, [0] * 3)]:
        try:
            print(method.__name__, method(x, y))
        except ArithmeticError as exc:
            print(method.__name__, type(exc).__name__)
```

<details>
<summary>独立核算脚本（保存到临时位置，在该项目目录运行）</summary>

```python
from pathlib import Path
from collections import defaultdict,Counter
import csv,gzip,itertools,math,statistics
p=Path('.')/'evidence/grid'
def key(r):return r['signal'],int(r['drift']),float(r['noise']),int(r['seed'])
with gzip.open(p/'sensors.csv.gz','rt') as fp:
 obs=defaultdict(list)
 for r in csv.DictReader(fp):
  a=obs[key(r)]
  assert len(a)==int(r['j'])
  a.append(tuple(map(float,(r['reference'],r['query'],r['truth']))))
trials=list(csv.DictReader((p/'trials.csv').open()))
seen=set(); scores=defaultdict(list)
for record in trials:
 k=key(record);method=record['method'];unique=(k,method);assert unique not in seen;seen.add(unique)
 X,Y,T=zip(*obs[k]);n=len(X); assert n==96
 true=[j+(-1 if k[-1]%2 else 1)*k[1]*math.sin(math.pi*j/95) for j in range(n)]
 assert max(abs(a-b) for a,b in zip(T,true))<1e-13
 r=n-1 if method=='full' else 0 if method=='linear' else int(method[1:])
 D={(0,0):(0,None)}; moves=((1,1),(1,0),(0,1))
 for i in range(1,n+1):
  for j in range(max(1,i-r),min(n,i+r)+1):
   pred=((i-a,j-b) for a,b in moves)
   valid=[k for k in pred if k in D]; win=min(valid,key=lambda k:D[k][0])
   D[i,j]=(D[win][0]+(X[i-1]-Y[j-1])**2,win)
 assert len(D)-1==int(record['cells']) and math.isclose(D[n,n][0],float(record['squared_cost']),rel_tol=1e-12)
 rows=defaultdict(list);pos=(n,n)
 while pos!=(0,0):
  i,j=pos;rows[j-1].append(i-1);pos=D[pos][1]
 err=[abs(statistics.fmean(rows[j])-t) for j,t in enumerate(T)];mae=statistics.fmean(err)
 assert math.isclose(mae,float(record['mae']),abs_tol=1e-12)
 scores[k[:3],method].append(mae)
def m(d,z,alg):return statistics.fmean(scores[('chirp',d,z),alg])
print('all',len(obs),'pairs',len(seen),'path costs, MAE, counts; H1',1-m(6,.12,'r8')/m(6,.12,'linear'),m(6,.12,'r8')-m(6,.12,'full'),1560/9216,'H2',m(18,0,'r8')-m(18,0,'full'))
```

</details>
