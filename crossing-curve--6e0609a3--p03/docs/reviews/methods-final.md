# P03 Crossing Curve 独立实现与方法评审

评审签名 `/root/review_methods`。审查角色为独立方法评审。

**最终判定　接受。** 在下述实验和工具适用范围内，初审发现已关闭，V3 方法与随附证据相符。最终冻结提交 `de74f5b86e8c06cfaa73f5b63f0ad86267f64905`。

初审冻结提交 `dd17269ebcb8c5a1a83532358913e0339c4cbaf5`。

以独立位集左右边界掩码和四向传播遍历 4×4 的 65,536 个占据状态，按占据数分组的 17 个贯通计数逐一等于保存值，k=6 得 390。利用 SciPy 二项尾概率把 64 个批次的阈值直方图变成七点 NZ 曲线，独立对照臂由各格点的 BFS 贯通数/16 得出。用 NumPy 按批次计算协方差，两个 7×7 矩阵的最大绝对差为 2.15×10⁻¹⁸。方差迹比为 0.09162473672，中心增量的实际方差除以对角和为 0.23868538347，分别低于方案的 0.30 和 0.60。两臂各用 64×112 个格子；每个概率点的有效抽样量、计算成本及同一排列产生的相关性均在说明中区分。

**初审发现**　在 2×2、两批、预算 7 的合法 raw 中，将首批阈值直方图换为 [0,0,0,0,7]。V1 接受并输出不可实现的曲线。L×L 网格剩余空点少于 L 个时，总有一整列被占据；首次穿越阈值的上限为 L²−L+1，2×2 的上限即 3。

**修正复验**　最终版本在 analyze 和 decompose 共用的 raw 校验中加入阈值上限。原伪数据现在抛出 invalid threshold histogram for batch 0。合法全量数据通过；新增的数值中心化也使恒定批均值的离散程度精确为零。

**V3 独立检验**　V3 基于经验阈值分布分解固定格子预算下的方差。独立用 SciPy 的二项 PMF 反向累加得到 Y=Pr(K≥T)，逐点计算 Var(Y)、E[Y(1−Y)] 和 R(1−R)，再应用每点样本数。七点四个指标与命令输出最大差 1.37×10⁻¹⁷。分配到七个概率点的指示变量、共享排列但保留随机 K、以及对 K 积分后的方差迹依次为 0.0537105382、0.0076729340、0.0036865566；积分消掉的方差为 0.0039863774。CLI 重算 JSON 等于签入产物。该归因条件于经验阈值分布，无须假定它是另一个测出的独立对照。

## 复现

在对应冻结提交的项目根目录中运行 `python -m unittest discover`，实测 13 项通过。使用 Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0。以下两个自包含探针均可从项目根目录以 `PYTHONPATH=. python /path/to/probe.py` 运行。

<details>
<summary>初始验证与边界反例</summary>

```python
import math,json
import numpy as np
from scipy.stats import binom
import crossing
def crosses(mask,l):
    left=sum(1<<(r*l) for r in range(l)); right=left<<(l-1); top=(1<<l)-1; bottom=top<<(l*(l-1))
    live=mask&top
    while live:
        newer=(live|((live&~left)>>1)|((live&~right)<<1)|(live>>l)|(live<<l))&mask
        if newer==live: break
        live=newer
    return bool(live&bottom)
counts=[0]*17
for state in range(1<<16):
    counts[state.bit_count()]+=crosses(state,4)
assert counts==json.load(open('evidence/exact-4.json'))['counts']
raw=json.load(open('evidence/raw.json')); H=np.array([d['threshold_histogram'] for d in raw['batches']])
T=binom.sf(np.arange(145)[:,None]-1,144,np.array(raw['probabilities']))
nz=H@T/112; bfs=np.array([d['bfs_crossings'] for d in raw['batches']])/16
cv=np.cov(nz.T); bcv=np.cov(bfs.T)
r=json.load(open('evidence/summary.json'))
mx=max(np.max(np.abs(mat-r['statistics'][arm]['batch_covariance'])) for arm,mat in [('bfs',bcv),('permutation',cv)])
print('exhaustive counts',counts,'covariance max abs error',mx)
print('trace,central',np.trace(cv)/np.trace(bcv),np.var(nz[:,4]-nz[:,2],ddof=1)/(cv[2,2]+cv[4,4]))
raw=crossing.simulate(crossing.configuration(2,2,7,123))
raw['batches'][0]['threshold_histogram']=[0,0,0,0,7]
try: crossing.analyze(raw); print('impossible T=4 accepted')
except ValueError as exc: print('rejected',exc)
```

</details>

<details>
<summary>最终入口及 V3 独立复算</summary>

```python
import json,subprocess,sys
import numpy as np
from scipy.stats import binom
r=json.load(open('evidence/raw.json')); p=r['probabilities']; n=r['config']['side']**2; B=r['config']['budget']
mass=np.sum([b['threshold_histogram'] for b in r['batches']],axis=0); mass=mass/mass.sum()
pmf=binom.pmf(np.arange(n+1)[:,None],n,np.array(p))
tails=np.cumsum(pmf[::-1],axis=0)[::-1]
EY=mass@tails; VarEY=np.sum(mass[:,None]*(tails-EY)**2,axis=0); EVar=mass@(tails*(1-tails))
data=json.loads(subprocess.check_output([sys.executable,'decompose.py','evidence/raw.json'])); saved=json.load(open('evidence/variance-budget.json')); assert data==saved
maxerr=0.
for field,arr in [('conditioned',VarEY/B),('integrated_out',EVar/B),('shared_indicator',EY*(1-EY)/B),('split_indicator',EY*(1-EY)*len(p)/B)]:
    maxerr=max(maxerr,np.max(abs(np.array([i[field] for i in data['points']])-arr)))
assert maxerr<1e-15
print('max error',maxerr,'trace',data['traces'],'summed conditional + integrated residual',max(abs((VarEY+EVar)-EY*(1-EY))))
```

</details>
