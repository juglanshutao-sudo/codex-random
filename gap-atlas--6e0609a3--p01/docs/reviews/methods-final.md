# P01 Gap Atlas 独立实现与方法评审

评审签名 `/root/review_methods`。审查角色为独立方法评审。

**最终判定　接受。** 在下述实验和工具适用范围内，初审发现已关闭，V3 方法与随附证据相符。最终冻结提交 `9d62cb26ab8435147324ce91bf822187bc4dbd65`。

初审冻结提交 `51a850e7e1a0a906618bdd695485a61ea0de480d`。

从种子恢复每次试验的时间、掩码和潜在曲线。独立手写线性基函数和 Hermite 多项式，按非均匀时间间隔计算内部调和斜率及单侧端点导数。两法仅使用掩码以外的观测；同一试验的两种缺失机制始终删除相同点数。已知曲线参与生成噪声和事后评分。评分时取留出时刻的等权 RMSE。对全部 2,048 行的两列 RMSE 逐一核对，最大绝对差为 8.33×10⁻¹⁷。对 128 个配对增益以试验为单位重抽 2,000 次，所得中位数为 0.7343260142，95% 区间为 [0.7154038549, 0.7476328417]，达到已登记的 0.20 / 0 两项阈值。

**初审发现**　只改变时间单位就能让有限曲线产生非有限插值。取 t/h=[0,1,2]、y=[0,1,0]，在 h/2 查询，正确结果为线性 0.5、PCHIP 0.75。V1 在 h=1e-155 时 PCHIP 为 -inf，在 h=1e180 时为 NaN。CSV 路径仅检查线性结果，可能写出带 filled 标签的无效值。

**修正复验**　最终实现先核对和变换时间及数值的量级，恢复单位后检查区间内预测的有限性。本次在三个单位 h=1、1e-155、1e180 均得到 PCHIP 0.75，通过真实 fill 命令也得到 0.5、0.75、filled。

**V3 独立检验**　V3 用 192 条独立实现、15 个噪声水平与两种掩码进行后续敏感性分析。每个试验的所有噪声水平共用同一扰动方向，程序将整条曲线及两种掩码作为联合重抽单位。逐一读取 5,760 行原始 RMSE，重新计算比值、30 个网格中位数及其逐点区间，再独立重建 2,000 条 bootstrap 曲线。首次下降穿零的观测网格区间分别为 iid [0.003,0.004] 和 burst [0.010,0.0125]。两类各 2,000 次出现穿零，相应首次区间端点包络为 [0.003,0.004] 和 [0.010,0.020]。这些端点描述测试网格分辨率，只对应此振荡族和实验设置。

## 复现

在对应冻结提交的项目根目录中运行 `python -m unittest discover -s tests`，实测 10 项通过。使用 Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0。以下两个自包含探针均可从项目根目录以 `PYTHONPATH=. python /path/to/probe.py` 运行。

<details>
<summary>初始验证与边界反例</summary>

```python
import csv, json, math
from pathlib import Path
import numpy as np
from gap_atlas import paired_masks, signal, fit

def reference(t,y,q):
    h=np.diff(t)
    d=np.diff(y)/h
    def endpoint(h0,h1,d0,d1):
        s=((2*h0+h1)*d0-h0*d1)/(h0+h1)
        return 0. if s*d0<=0 else (3*d0 if d0*d1<=0 and abs(s)>3*abs(d0) else s)
    m=np.zeros(len(t))
    m[0]=endpoint(h[0],h[1],d[0],d[1]); m[-1]=endpoint(h[-1],h[-2],d[-1],d[-2])
    for j in range(1,len(t)-1):
        if d[j-1]*d[j]>0:
            w1,w2=2*h[j]+h[j-1],h[j]+2*h[j-1]
            m[j]=(w1+w2)/(w1/d[j-1]+w2/d[j])
    i=np.searchsorted(t,q)-1
    z=(q-t[i])/h[i]
    return ((1-z)*y[i]+z*y[i+1],
        (1+2*z)*(1-z)**2*y[i]+z*(1-z)**2*h[i]*m[i]+z*z*(3-2*z)*y[i+1]+z*z*(z-1)*h[i]*m[i+1])
rows=list(csv.DictReader(open("evidence/default/trials.csv")))
gains=[]; maxerr=0
for row in rows:
    trial=int(row["trial"])
    stream=lambda i:np.random.default_rng([20261201,trial,i])
    t=np.r_[0,np.cumsum(stream(0).lognormal(0,.38,120))]; t/=t[-1]
    a,b=paired_masks(121,.25,6,stream(1)); assert a.sum()==b.sum()==int(row["held_out"])
    mask=a if row["pattern"]=="iid" else b
    rng=stream(2+["oscillation","transition","kink","pulse"].index(row["family"]))
    y=signal(t,row["family"],rng)
    obs=y+float(row["noise"])*rng.standard_normal(121)*np.ptp(y)
    preds=reference(t[~mask],obs[~mask],t[mask])
    errs=[np.sqrt(np.mean((p-y[mask])**2)) for p in preds]
    maxerr=max(maxerr,*[abs(e-float(row[k])) for e,k in zip(errs,["linear_rmse","pchip_rmse"])])
    if row['family']=='oscillation' and row['noise']=='0.0' and row['pattern']=='iid':
        gains.append(1-errs[1]/errs[0])
gains=np.array(gains)
boot=np.median(gains[np.random.default_rng([20261201,76012,0]).integers(128,size=(2000,128))],axis=1)
print(len(rows),maxerr,np.median(gains),np.quantile(boot,[.025,.975]).tolist())
for scale in [1,1e-155,1e180]:
    with np.errstate(all="ignore"):
        print(scale,fit(np.array([0.,scale,2*scale]),np.array([0.,1,0]),np.array([.5*scale]))[1].tolist())
```

</details>

<details>
<summary>最终入口及 V3 独立复算</summary>

```python
import csv, json, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
summary=json.load(open("evidence/noise-sweep/summary.json"))
levels=summary["levels"]; cfg=summary["config"]; nt,nb=cfg["trials"],cfg["bootstrap"]
gains=np.full((nt,len(levels),2),np.nan)
patterns=['iid','burst']
for r in csv.DictReader(open('evidence/noise-sweep/trials.csv')):
    i,j,k=int(r['trial']),levels.index(float(r['noise'])),patterns.index(r['pattern'])
    assert np.isnan(gains[i,j,k])
    gains[i,j,k]=1-float(r['pchip_rmse'])/float(r['linear_rmse'])
assert np.isfinite(gains).all()
rng=np.random.default_rng([cfg["seed"],991031])
curves=np.array([np.median(gains[rng.choice(nt,nt)],axis=0) for _ in range(nb)])
for k,pattern in enumerate(patterns):
    target=summary['patterns'][pattern]; obs=np.median(gains,axis=0)[:,k]
    first=[next(((levels[j-1],levels[j]) for j in range(1,len(levels)) if x[j-1]>0>=x[j]),None) for x in curves[:,:,k]]
    endpoints=[x for x in first if x is not None]
    bracket=np.quantile(np.array(endpoints),[.025,.975],axis=0,method='inverted_cdf').diagonal().tolist() if endpoints else None
    assert bracket==target['first_bracket_envelope'] and len(endpoints)==target['bootstrap_crossings']
    np.testing.assert_allclose([[x['median_gain'],*x['gain_interval']] for x in target['points']],
                               np.column_stack((obs,np.quantile(curves[:,:,k],[.025,.975],axis=0).T)),atol=2e-14)
    print(pattern,len(endpoints),bracket,target['observed_downcrossings'])
with tempfile.TemporaryDirectory() as directory:
    p=Path(directory); (p/'in.csv').write_text('time,value\n0,0\n5e-156,\n1e-155,1\n2e-155,0\n')
    subprocess.run([sys.executable,'gap_atlas.py','fill',str(p/'in.csv'),str(p/'out.csv')],check=True,capture_output=True)
    r=list(csv.DictReader((p/'out.csv').open()))[1]; assert (r['status'],float(r['linear']),float(r['pchip']))==('filled',.5,.75)
    print('CSV midpoint',r['linear'],r['pchip'],r['status'])
```

</details>
