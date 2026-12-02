# P03 · 消去秩册 · V1 独立复现与反例

评审任务为核验有限域上的固定零型抵消率及结构秩上界。评审人 `/root/audit_replication`，2026-12-01 UTC。冻结提交 `d0fe6318c091d35e716593effedc12669cf1e030`，路径 `rank-cancellation--68f0cdf3--p03`。环境为 Linux、CPython 3.12.14。以下命令从冻结项目目录执行。

## 重建和独立行列式检验

```sh
python3 -B -m unittest -q
python3 -B ledger.py study --out /tmp/reva68_p03
for f in samples.csv.gz exhaustive.csv.gz results.json; do
    cmp "evidence/$f" "/tmp/reva68_p03/$f" || exit 1
done
```

8 项测试通过。三个文件逐字节相同，抽样文件 SHA-256 为 `07bdf5a7dcf74f2e3c0f93dda57685254781837b74bfcc1c0f806c7495ce439a`。我从原始行取得数值和支撑，对 1,568 个二阶样本独立求 ad−bc，对 12,288 个四阶样本独立展开全部 24 个排列乘积。四阶循环的左上三阶上三角子式恒非零，所以行列式为零时域上秩恰为 3。逐行计算结果与归档秩全部一致。逐字段核对非零值范围及重复标识的唯一性。

| 面板 | 结果 |
|---|---|
| 全非零二阶，F₃、F₅、F₇ | 分别降秩 8/16、64/256、216/1,296 |
| 四阶循环，F₅、F₁₁、F₃₁ 的独立边权 | 各 1,024 例中分别降秩 231、120、31 次 |
| 同一循环，行列因子 | 三域共 3,072 次全部降秩 |
| 上三角控制，两种赋值 | 三域共 6,144 次均满秩 |

H1、H2、对照均通过。最大匹配给出的上界不依赖所填非零值，实际秩取决于域和代数关系。

## 奇数循环与域特征

将四阶偶循环换作三阶循环，行分别为 (1,1,0)、(0,1,1)、(1,0,1)。其两个完美匹配在行列式展开中都带正号，整数行列式为 2。用同一个证书入口分析并核验，F₂、F₃、F₅ 上结构秩都是 3，域上秩依次是 2、3、3。三种情况下的一个二阶子式均为 1。乘以任意非零行列因子不会改变各域内秩。把“相关赋值在四阶循环必降秩”推广到所有循环会在奇特征三阶循环上失败。

冻结版的四阶结论通过。将奇偶性或域特征作为拓展时，宜公布上面这个带两个完美匹配的矩阵及证书。若更换循环方向、尺寸、特征或非零分布，复验条件是保留行优先支撑映射，独立计算行列式，验证不同域的匹配上界和相应非零子式。

## 可执行的独立审查

将代码保存为 `/tmp/review-p03.py`，在项目目录执行 `PYTHONPATH=. python3 -B /tmp/review-p03.py`。仅最后的证书调用导入项目代码，全部归档样本的秩由评审实现独立重算。

```python
import csv, gzip
from collections import Counter
from itertools import permutations
from math import prod
from rank import analyze,verify
counts=Counter()
with gzip.open('evidence/exhaustive.csv.gz','rt') as f:
    seen=set()
    for row in csv.DictReader(f):
        p,a,b,c,d,r=map(int,(row[k] for k in ('prime','a','b','c','d','field_rank')))
        assert (p,a,b,c,d) not in seen and all(0<x<p for x in (a,b,c,d))
        seen.add((p,a,b,c,d))
        assert r==1+int((a*d-b*c)%p!=0)
        counts[p,r]+=1
    assert len(seen)==1568
print("2x2",sorted(counts.items()))
counts=Counter()
with gzip.open('evidence/samples.csv.gz','rt') as f:
    seen=set()
    for row in csv.DictReader(f):
        name,p,model=row['support'],int(row['prime']),row['model']
        key=(name,p,model,int(row['seed']),int(row['trial']))
        assert key not in seen
        seen.add(key)
        vals=list(map(int,row['nonzero_values_row_major'].split()))
        assert len(vals)==(8 if name=='cycle4' else 10) and all(0<x<p for x in vals)
        it=iter(vals)
        M=[[next(it) if (i==j or (i+1)%4==j if name=='cycle4' else i<=j) else 0
            for j in range(4)] for i in range(4)]
        det=sum((-1)**sum(a>b for t,a in enumerate(perm) for b in perm[t+1:]) *
                prod(M[i][j] for i,j in enumerate(perm)) for perm in permutations(range(4)))
        # All cycle instances have an invertible 3x3 upper-triangular leading minor.
        assert int(row['field_rank'])==3+int(det%p!=0)
        counts[name,p,model]+=int(det%p==0)
    assert len(seen)==12288
print("4x4",sorted(counts.items()))
T=[[1,1,0],[0,1,1],[1,0,1]]
for p in (2,3,5):
    cert=analyze(T,3,p)
    verify(cert)
    print("odd cycle",p,cert["structural_rank"],cert["field_rank"])
```
