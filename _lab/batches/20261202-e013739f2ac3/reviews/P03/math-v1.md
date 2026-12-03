# 热步竞时 · 问题、文献与方法独立评审

评审者 `/root/review_math`，由 `/root` 派单，未参与该项目设计、实现或实验。批次 `20261202-e013739f2ac3`，P03，V1 提交 `4815ade19056aa59f43efd1bf7c5f6376209eadb`。本次只读取冻结目录。

方案文件的 SHA-256 为 `21094058315a8134a601c9b343575a14815ca113f65062c172088a147b3f7dd3`，与所存校验文件一致。我查阅了 Git 父提交，该项目的方案、结果同时首次进入 V1 提交。哈希能证实内容对应，独立可查的 Git 历史尚不能证明落盘与运行的先后。上述先后由作者的阶段记录说明。

原始论文导出稳定超步，并明确只有周期末是近似解、阶段值是中间计算；它以正定矩阵推导强稳定性。本问题周期离散拉普拉斯有零特征值，常数模态必须保持 1。作者纳入该模态，并按实际算子调用计费，同精度比较的物理终时和空间离散一致。[Alexiades、Amiez 和 Gremaud，第 2 节](https://web.math.utk.edu/~vasili/va/descr/sts.CNME96.pdf)

**要求修改 M1。** 预案在合法周期数区间只选十二个增倍率取整，两个方法的采样密度因基本周期长度而异。正文已说明离散搜索的范围，但读者无法知道候选网格是否改变排序。我按原 S、T、阻尼、阶段数和误差定义，枚举从 ceil(T/S) 至 ceil(32T/S) 的每个整数周期数。按两个非零模态的标量乘积独立计算终态。混合场的相对能量权重为 0.5 和 0.09。这里没有用项目的 heat.py 或 study.py。

| 条件 | 注册候选 Euler / STS | 同界整数候选 Euler / STS |
| --- | ---: | ---: |
| N=128，固定终时，低频，0.01 | 263 / 40 | 263 / 40 |
| N=128，固定终时，低频，0.0001 | 394 / 896 | 364 / 652 |
| N=128，短终时，混合，0.0001 | 12 / 12 | 11 / 12 |

24 格有 12 格中至少一方最低调用数改变，一格排序改变。加密后 STS 胜 13、负 9、平 2；原为胜 13、负 8、平 3。主检验及至少一个反例的结论都成立。该整数扫描使用固定六个 STS 构型，也未搜索所有阻尼或任意非均匀序列，无法推出连续参数的全局最优。

**验收。** 添加事后候选密度敏感性结果，至少用真实空间算子独立跑回上述从平到负的一格，并复核主条件。若给出完整扫描，保存各条件最优方案、最快合格实测误差和论文口径同名成本；原假设仍按原候选判定。

## 复算命令

从上述冻结版本的项目根目录执行。以下为实际运行的评审探针，工作目录替代了临时脚本中的绝对冻结路径。

```bash
OPENBLAS_NUM_THREADS=1 python3 -B - <<'PY'
import numpy as np, math, csv
from pathlib import Path
p = Path.cwd()
with (p/'results/matched.csv').open() as f: rows=list(csv.DictReader(f))
changes=0; signs=0; counts=[0,0,0]
for r in rows:
    n=int(r['n']); T=float(r['total']); tol=float(r['tolerance']); f=r['field']
    l=np.array([4*n*n*math.sin(math.pi/n)**2,4*n*n])
    h=.5/n**2
    w=np.array(dict(low=(1,0),high=(0,1),mixed=(.5,.09))[f])
    def opt(config):
        best=None
        for s,nu in config:
            tau=np.array([h]) if s==1 else h/(1+nu-(1-nu)*np.cos((2*np.arange(1,s+1)-1)*math.pi/(2*s)))
            jj=np.arange(math.ceil(T/sum(tau)),math.ceil(32*T/sum(tau))+1)
            z=1 - l[:,None,None]*tau[None,None,:]*T/(jj[None,:,None]*sum(tau))
            yy=z.prod(axis=2)**jj
            err=np.sqrt((w[:,None]*(yy-np.exp(-l*T)[:,None])**2).sum(axis=0)/sum(w))
            ok=np.flatnonzero(err<=tol)
            if len(ok):
                costs=int(jj[ok[0]])*s
                best=costs if best is None else min(costs,best)
        return best
    e=opt([(1,0)]); s=opt([(a,b) for a in (4,8) for b in (.001,.02,.08)])
    re=int(r['Euler_calls']); rs=int(r['STS_calls'])
    changes+=(e,s)!=(re,rs); signs+=np.sign(e-s)!=np.sign(re-rs)
    counts[np.sign(e-s)+1]+=1
    if (np.sign(e-s)!=np.sign(re-rs)) or (n==128 and f=='low' and r['horizon']=='fixed'):
        print(n,r['horizon'],f,tol,'registered',re,rs,'dense',e,s)
print('changed absolute',changes,'changed ranking',signs,'dense counts STS dearer/tie/cheaper',counts)
PY
```
