# P04 Block Season 独立实现与方法评审

评审签名 `/root/review_methods`。审查角色为独立方法评审。

**最终判定　接受。** 在下述实验和工具适用范围内，初审发现已关闭，V3 方法与随附证据相符。最终冻结提交 `96bf4506440aef4d4d4c1ea7622da53f4339496f`。

初审冻结提交 `522b56f55c4fc267b8c75e5ce89da8688bcbc607`。

原方案已指定高斯平稳 AR(1) 网格、三种块法、主条件与“配对覆盖率差下界>0.10”的门槛。各方法共享一条原序列并有独立重抽流；移动块按实际块池中心构造基本区间。以独立滤波器恢复 n=128、ρ=0.7 的第 0、139、599 条记录，再从整段原始观测直接拼接每次重抽的完整序列，对照三种方法各 499 个重抽均值。九条重建区间的端点最大绝对差为 2.22×10⁻¹⁶。再从 600 条原始记录重新配对，移动块 8 相对 IID 新增 167 次覆盖、失去 0 次，差 0.2783333333，95% 蒙特卡罗区间 [0.2424423288,0.3142243378]。这支持指定的覆盖率改善；这两种方法在该格点都低于 95% 标称水平。

**初审发现**　对 [1e200,−1e200,1e200,−1e200] 以 IID 重抽，样本均值等于 0，精确条件标准误为 5e199。V1 对离均差直接平方，导致 bootstrap_se=inf，实际 CLI 无法将结果序列化为 JSON。

**修正复验**　最终版本在内部用二的幂改变计算单位，完成统计量后恢复。对原反例同时调用函数和真实 CLI，均得到有限 5e199；独立复算的常规单位区间维持原精度。

**V3 独立检验**　V3 给出 AR(1) 下 E[SE*²] 的有限样本理论参考。对所有 132 个条件独立构造稠密 Toeplitz 协方差矩阵 Σ 和逐块均值矩阵 A。中心化各行得到 D，由 diag(DΣDᵀ) 的均值除以每次抽取的块数得到参考值；再用逐条记录直接计算 SE 的均方根。132 行归一化理论值、经验值的最大绝对差分别为 1.56×10⁻¹⁵、1.12×10⁻¹⁵。这里校准的是条件标准误的均方根，覆盖率仍由独立生成记录的区间覆盖数估计。

## 复现

在对应冻结提交的项目根目录中运行 `python -m unittest discover -s tests`，实测 13 项通过。使用 Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0。以下两个自包含探针均可从项目根目录以 `PYTHONPATH=. python /path/to/probe.py` 运行。

<details>
<summary>初始验证与边界反例</summary>

```python
import csv,gzip,math
from statistics import NormalDist
import numpy as np
from scipy.signal import lfilter
from block_season import bootstrap
from collections import defaultdict
rows=defaultdict(dict)
with gzip.open('evidence/default/trials.csv.gz','rt') as f:
    for r in csv.DictReader(f):
        if int(r['n'])==128 and float(r['rho'])==.7:
            rows[int(r['trial'])][r['method'],int(r['length'])]=r
comb=[]; max_error=0
for i,rr in rows.items():
    hits=[float(rr[m,l]['lower'])<=0<=float(rr[m,l]['upper']) for m,l in [('moving',8),('iid',1)]]
    comb.append(int(hits[0])-int(hits[1]))
    if i not in (0,139,599):continue
    rho=.7; eps=np.random.default_rng([405119,128,2,i,0]).standard_normal(128)
    eps[1:]*=math.sqrt(1-rho**2); x=lfilter([1],[1,-rho],eps)
    for m,l,m_id in [('moving',8,3),('fixed',8,2),('iid',1,1)]:
        starts=np.arange(129-l) if m=='moving' else np.arange(0,128,l)
        idx=np.random.default_rng([405119,128,2,i,m_id,l]).integers(len(starts),size=(499,128//l))
        sampled=x[starts[idx][:,:,None]+np.arange(l)]
        cm=np.mean([x[s:s+l].mean() for s in starts]); residual=sampled.mean(axis=(1,2))-cm
        lo,hi=x.mean()-np.quantile(residual,[.975,.025]); target=rr[m,l]
        max_error=max(max_error,abs(lo-float(target['lower'])),abs(hi-float(target['upper'])))
x=np.array(comb); margin=NormalDist().inv_cdf(.975)*x.std(ddof=1)/len(x)**.5
print('gains/losses',sum(x==1),sum(x==-1),'difference and limits',x.mean(),[x.mean()-margin,x.mean()+margin],'individual max error',max_error)
with np.errstate(all='ignore'):
    inter=bootstrap([1e200,-1e200,1e200,-1e200],1,'iid',99,np.random.default_rng(1))
print('high scale SE',inter.bootstrap_se,'expected',5e199)
```

</details>

<details>
<summary>最终入口及 V3 独立复算</summary>

```python
import csv, gzip, math,subprocess,sys,tempfile,json
from pathlib import Path
from collections import defaultdict
import numpy as np
emp=defaultdict(list)
for row in csv.DictReader(gzip.open('evidence/default/trials.csv.gz','rt')):
    if row['method']!='oracle':
        emp[int(row['n']),float(row['rho']),int(row['length']),row['method']].append(float(row['conditional_se']))
worst=[0,0]; count=0
for row in csv.DictReader(open('evidence/calibration.csv')):
    n,rho,l,m=int(row['n']),float(row['rho']),int(row['length']),row['method']
    idx=np.arange(n); sigma=rho**abs(idx[:,None]-idx[None,:]); oracle=np.sqrt(sigma.mean())
    starts=np.arange(n-l+1) if m=='moving' else np.arange(0,n,l)
    avg=np.array([((k<=idx)&(idx<k+l))/l for k in starts]); coeff=avg-avg.mean(axis=0)
    spread=np.einsum('ij,ij->i',coeff@sigma,coeff).mean()/(n//l)
    computed=(np.sqrt(max(0,spread))/oracle,np.linalg.norm(emp[n,rho,l,m])/np.sqrt(len(emp[n,rho,l,m]))/oracle)
    for i,key in enumerate(['expected_rms_ratio','measured_rms_ratio']): worst[i]=max(worst[i],abs(float(row[key])-computed[i]))
    count+=1
assert max(worst)<1e-12
with tempfile.TemporaryDirectory() as td:
    file=Path(td)/'scaled.csv'; file.write_text('x\n1e200\n-1e200\n1e200\n-1e200\n')
    answer=json.loads(subprocess.check_output([sys.executable,'block_season.py',str(file),'--method','iid','--draws','99']))
    assert answer['bootstrap_se']==5e199
    print('CLI SE',answer['bootstrap_se'],'calibration rows',count,'maximum analytic/observed ratio errors',worst)
```

</details>
