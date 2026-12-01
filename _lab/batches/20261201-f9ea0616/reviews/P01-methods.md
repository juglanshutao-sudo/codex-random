# P01 · Doorway Chain 方法审查

批次 20261201-f9ea0616。评审任务 `/root/catalog` 独立于项目研究与实现，使用 CPython 3.12.14。

| V1 审查对象 | Git 提交或 SHA-256 |
| --- | --- |
| 提交 | `112d006164e966a7de271a4461d8546cb4b80ac2` |
| `PROTOCOL.md` | `bac2104aea475c169680ff8b7fb44227ae0b86a59cab93246fa913a4e1aa9759` |
| `doorway.py` | `bf2ef84e6dd08f96325f07a3c686b1d79358a622632345d5577d4a1a50ade9fe` |
| `evidence/v1/summary.csv` | `771885a2525b2311e1b680e4e5c5386610d4d3bc5c49c4b4f73afa07cac6780d` |

## V1 独立核查

评审在 V1 程序出现前读取预案，以 NumPy 2.3.5 从邻接矩阵构造每种提议核，分别修正为 Metropolis 核后按 7∶1 混合。逐步传播后比较全部 72 个条件，预期占用率、穿越数及末态总变差的最大绝对误差依次为 1.24×10⁻¹⁴、2.62×10⁻¹²、9.49×10⁻¹⁵。对 6,912 条原始检查点复算独立链均值、标准误并逐行核对提议与权重查询预算。主检验偏差改善 0.379186，穿越倍数 41.5，完整图对照差异 0.00001453。三项均满足。原始三个测试通过。

向作者提出应同时呈现逐链误差或其方差。平均偏差可能很小，单次轨迹依然可能严重偏离。

最终版本复验待作者冻结 V2/V3。

## 可重做的独立检查

在项目目录执行。先将以下各段以其标注文件名保存于 `/tmp/f9methods/`（`mkdir -p /tmp/f9methods`）。逐段命令与校验脚本如下。

<details><summary>p01_oracle.py</summary>

`PYTHONPATH=. python3 -B /tmp/f9methods/p01_oracle.py` · SHA-256 `c547dda37b7566d68e9b9c35bb6caa60a305dc3c95c4829af47495ca687c46b5`

```python
import itertools
import json
import numpy as np

def oracle(m,r,graph,method):
    n = 2 * m
    side = np.arange(n) >= m
    w = (np.arange(n)%m+1)*np.where(side,r,1)
    local = np.not_equal.outer(np.arange(n),np.arange(n))
    if graph == 'doorway':
        local &= ~np.not_equal.outer(side, side)
        local[0,m]=local[m,0]=True
    q = local/local.sum(axis=1)[:,None]
    def metropolis(q):
        kernel = np.minimum(q, q.T*w[None,:]/w[:,None])
        return kernel+np.diag(1-kernel.sum(axis=1))
    P = metropolis(q)
    if method == 'mixed':
        P = (7*P+metropolis(np.full((n,n),1/n)))/8
    law = np.where(side,0,w).astype(float); law /= law.sum()
    true = w/w.sum()
    assert abs((true@P)-true).max()<1e-12
    side_prob=(P*np.not_equal.outer(side,side)).sum(axis=1)
    right=cross=0.
    for t in range(1,1025):
        cross += law@side_prob
        law = law@P
        right += law[side].sum()
        if t in [64,256,1024]:
            yield {'m':m,'r':r,'T':t,'graph':graph,'method':method,
                   'occupancy':right/t,'crossings':cross,'tv':abs(law-true).sum()/2}
rows=[row for args in itertools.product([6,12,24],[1,4],['doorway','complete'],['local','mixed']) for row in oracle(*args)]
json.dump(rows,open('/tmp/f9methods/p01_oracle.json','w'))
for row in rows:
    if (row['m'],row['r'],row['T'])==(12,1,256):
        print(row)
```

</details>

<details><summary>p01_check.py</summary>

`PYTHONPATH=. python3 -B /tmp/f9methods/p01_check.py` · SHA-256 `f8a62a57217225e887943b78fc06aac48b25a155a2d303352341c9100d6cd35a`

```python
import csv,json,statistics,math
from collections import defaultdict
from pathlib import Path
base=Path('evidence/v1')
expect=json.load(open('/tmp/f9methods/p01_oracle.json'))
oracle={(x['graph'],x['m'],x['r'],x['method'],x['T']):x for x in expect}
def key(r):return (r['graph'],int(r['m']),int(r['r']),r['method'],int(r['t']))
chains=defaultdict(list)
for r in csv.DictReader((base/'chains.csv').open()):
    assert int(r['t'])==int(r['attempts'])==int(r['target_reads'])
    chains[key(r)].append(r)
maximum=[0]*3
for r in csv.DictReader((base/'summary.csv').open()):
    k=key(r); o=oracle.pop(k); raw=chains.pop(k)
    assert {int(v['seed']) for v in raw}==set(range(96)) and len(raw)==96
    for i,(col,ind) in enumerate([('expected_occupancy','occupancy'),('expected_crossings','crossings'),('terminal_tv','tv')]):
        maximum[i]=max(maximum[i],abs(float(r[col])-o[ind]))
    for column,raw_col,scale in [('occupancy','right_visits',k[-1]),('crossings','crossings',1)]:
        values=[int(v[raw_col])/scale for v in raw]
        assert abs(statistics.mean(values)-float(r['observed_'+column]))<1e-12
        assert abs(statistics.stdev(values)/math.sqrt(96)-float(r[column+'_se']))<1e-12
assert not oracle and not chains and max(maximum)<1e-9
print('72 groups, 6,912 rows; max abs independent error occupancy/crossings/TV =',maximum)
```

</details>

