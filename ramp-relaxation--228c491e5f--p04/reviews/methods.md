# P04 方法与实现独立评审

2026-12-01 UTC，评审人 /root/methods。冻结提交 `2d263364d9d8180bbc0638b1cb31cc735fb6f2f2`，项目 `ramp-relaxation--228c491e5f--p04`。协议 SHA-256 `d6012995d591af218040271794c37851190aaaf25af0f1448aa5266b551a92f8` 与代码及摘要一致。登记回执 `cab2cc34b06953d88d844a56d5975b02102b8daa` 与批次登记记录相符。CPython 3.12.14、NumPy 2.3.5。

## 裁决与方法

登记的四格均通过预设上界 0.80。取强制斜坡加载 1024 中点平均作生成真值，噪声按曲线与时间独立，归一化 0.03 MPa 对应应力 300 Pa。两种拟合使用同一保持段、同一已知时间常数、相同自由截距与无约束最小二乘；差别是两指数基列的斜坡衰减因子。矩阵列空间相同，两法预测几乎一致。模量的物理含义取决于加载历程，仅用保持段残差无法识别时长或验证参数恢复优势。主损失只计两个支路的相对平方误差。四格独立种子来自回执，不同方法的重抽样在同一曲线上配对。98.75% 边际百分位区间用 Bonferroni 得到近似 95% 联合覆盖，没有把它当作精确有限样本保证。

独立用一步伪逆及解析列变换从 4000 行原始 Pa 读数恢复估计及损失，再重算 8000 个配对 bootstrap 比。逐数最大绝对误差均小于 2×10⁻¹³。四格区间依次为 [0.41711,0.45609]、[0.42465,0.47225]、[0.28047,0.31135]、[0.30923,0.34417]。理想高斯线性模型给出可闭式计算的期望风险比 0.43334、0.43921、0.29203、0.31796。

## 反例、影响与验收

1. 导入 CSV 使用 `DictReader` 后仅检查必需列的集合。输入表头 `hold_s,stress_pa,stress_pa`，数据行依次为 `0,9000,0`、`1,7000,0`、`2,4000,0`、`3,3000,0`。`python3 -B relax.py fit /tmp/methods-228c491e5f/ambiguous.csv --strain .01 --duration .12 --taus .3 2` 退出 0，两法的三个模量及 RMSE 全为 0。重名的最后一列静默覆盖第一列。影响是数据导入的完整性，注册模拟内部生成观测故不受影响。验收须拒绝歧义表头、无名溢出列并给出诊断，同时继续解析有效命名列。
2. 同样四个时长单元、固定时间点和自由拟合，归一化白噪声 SD 改为 0.20 MPa，理论 RMSE 比为 1.06668、1.08124、1.63199、1.78234。登记比较的改进在该范围全部反转。若报告用于指导读者选模型，须同时给出修正后的方差放大和噪声条件；这组探索性计算独立于主判定。

## 已执行命令及证据

在项目目录设置 `OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1`，`python3 -B -m unittest -v` 获 7 项通过。`python3 -B study.py --out /tmp/methods-228c491e5f/p04` 重建两份 gzip CSV 及摘要，`diff -qr evidence/formal /tmp/methods-228c491e5f/p04` 返回 0。


## 独立计算的实际命令

在冻结项目目录执行以下命令即可复核独立运算。

```sh
python3 -B - <<'PY'
import csv,gzip,json,hashlib
from pathlib import Path
import numpy as np
b=Path('evidence/formal'); meta=json.loads((b/'summary.json').read_text())
reg=json.loads(next(Path('..').glob('_lab/batches/*/registration.json')).read_text())
assert meta['receipt']==reg['accepted_commit']
assert hashlib.sha256(Path('PROTOCOL.md').read_bytes()).hexdigest()==meta['protocol_sha256']
q=np.array(meta['hold_times_s']); tau=np.array([.3,2.]); true=np.array([.35,1.2,.6])
X=np.column_stack((np.ones(len(q)),np.exp(-q[:,None]/tau)))
pinv=np.linalg.pinv(X)
def scale(d): return np.r_[1,-np.expm1(-d/tau)/(d/tau)]
with gzip.open(b/'curves.csv.gz','rt') as f: raw=list(csv.DictReader(f))
with gzip.open(b/'resamples.csv.gz','rt') as f: boot=list(csv.DictReader(f))
for c in meta['cells']:
    i=c['cell']; t=c['actual_duration_s']; sc=scale(c['reported_duration_s'])
    sub=[r for r in raw if int(r['cell'])==i]
    assert [int(r['trial']) for r in sub]==list(range(1000))
    y=np.array([[float(r[f'stress_pa_{j:02d}']) for j in range(32)] for r in sub])/10000
    step=y@pinv.T; ramp=step/sc
    losses=[]
    for method,z in [('step',step),('ramp',ramp)]:
        expected=np.array([[float(r[f'{method}_{k}_mpa']) for k in ('equilibrium','fast','slow')] for r in sub])
        loss=np.mean((z[:,1:]/true[1:]-1)**2,axis=1); losses.append(loss)
        assert np.max(np.abs(z-expected))<2e-13
        np.testing.assert_allclose(loss,[float(r[f'{method}_loss']) for r in sub],rtol=0,atol=2e-13)
    idx=np.random.Generator(np.random.PCG64(c['bootstrap_seed'])).integers(1000,size=(2000,1000))
    draws=np.sqrt(losses[1][idx].mean(1)/losses[0][idx].mean(1))
    exported=[float(r['rmse_ratio']) for r in boot if int(r['cell'])==i]
    np.testing.assert_allclose(draws,exported,rtol=0,atol=2e-13)
    ci=np.quantile(draws,[.00625,.99375])
    np.testing.assert_allclose(ci,c['interval'],rtol=0,atol=2e-13)
    # Closed-form expected risk of the least-squares estimator under ideal synthetic Gaussian noise.
    for sd in (.03,.20):
        v=sd**2*np.diag(pinv@pinv.T)
        risks=[np.mean((((true*scale(t)/f-true)**2+v/f**2)/true**2)[1:]) for f in (np.ones(3),sc)]
        print('cell, SD, expected ratio',i,sd,np.sqrt(risks[1]/risks[0]))
    print('paired CI',i,ci)
print('curves and resamples verified',len(raw),len(boot))
PY
```
