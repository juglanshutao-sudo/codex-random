# P04 方法与实现独立复验

2026-12-01 UTC，评审人 /root/methods。冻结提交 `61d4e7750b1cc2af7562565d5b5b0096c692e9dc`，项目 `ramp-relaxation--228c491e5f--p04`。CPython 3.12.14、NumPy 2.3.5、OpenBLAS 单线程。`relax.py` SHA-256 为 `8ff4a1f9f8fceb7a417af8538f965fb4c6aeada50db98094af617af843b590e2`，`risk.py` 为 `3af503d4fbaf9e28722f328d566764fd78904e7ae87642c0b0b04e3447fbd4d2`。

**初评问题已闭环。** 通过实际 `fit` 入口，包含两个 `stress_pa` 列且内容互异的 CSV 退出 2 并指明重名列。两列表头、三格数据也退出 2，定位到第二行。带命名元数据、列顺序互换、大小写与空格的有效文件退出 0，成功拟合全部 4 条记录。

4,000 条正式曲线与 8,000 个重抽比通过初评的独立再计算。事后部分使用独立正规方程、各方法的真实设计矩阵、含截距的协方差计算。逐行校验 1,048 个解析条件，两种总体 RMSE 及其比值的最大绝对差 1.21×10⁻¹³。四个条件的 16 个噪声或首帧门槛，代回风险比与目标 0.8 或 1 的误差均小于 2×10⁻¹²。公开的四个 2,000 Pa 风险比独立得到 1.06668、1.08124、1.63199、1.78234。保持 300 Pa 但将首帧推迟到 1 s，四格比为 1.17164、1.19362、2.73700、3.00225。上述失效区间与原四个预注册结果在 README 分开报告，符合模型内总体风险与有限模拟的不同含义。

## 复现记录

在冻结项目目录执行。13 项 unittest 通过。正式压缩 CSV 与摘要相较初评版逐字节一致，探索性两张 CSV 可逐字节重建。

```sh
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
python3 -B -m unittest -q
python3 -B study.py --out /tmp/methods-228c491e5f/p04-c
diff -qr evidence/formal /tmp/methods-228c491e5f/p04-c
python3 -B risk.py --out /tmp/methods-228c491e5f/p04-c-risk
cmp evidence/exploratory/sensitivity.csv /tmp/methods-228c491e5f/p04-c-risk/sensitivity.csv
cmp evidence/exploratory/thresholds.csv /tmp/methods-228c491e5f/p04-c-risk/thresholds.csv
```


## 独立复算及原反例命令

在同一目录执行。

```sh
python3 -B - <<'PY'
import csv,sys,subprocess,tempfile,json
from pathlib import Path
import numpy as np
taus=np.array([.3,2]); truth=np.array([.35,1.2,.6])
def fit_risk(first,noise,actual,reported):
    times=np.geomspace(first,12,32); basis=np.column_stack((np.ones(32),np.exp(-times[:,None]/taus)))
    # Independent covariance via (X'X)^-1, including intercept in the fit.
    attenuation=lambda t: np.r_[1,(1-np.exp(-t/taus))*taus/t]
    signal=basis@(truth*attenuation(actual))
    roots=[]
    for div in [np.ones(3),attenuation(reported)]:
        X=basis*div; gram=X.T@X
        estimate=np.linalg.solve(gram,X.T@signal)
        var=(noise/10000)**2*np.linalg.inv(gram).diagonal()
        roots.append(np.sqrt(np.mean((((estimate-truth)**2+var)/truth**2)[1:])))
    return np.array(roots+[roots[1]/roots[0]])
rows=list(csv.DictReader(open('evidence/exploratory/sensitivity.csv')))
maxerr=0.
for row in rows:
    x=fit_risk(*(float(row[k]) for k in ('first_s','noise_pa','actual_s','reported_s')))
    err=max(abs(x-np.array([float(row[k]) for k in ('step_rmse','ramp_rmse','ratio')])))
    maxerr=max(maxerr,err)
assert maxerr<1e-9
for row in csv.DictReader(open('evidence/exploratory/thresholds.csv')):
    a,b=float(row['actual_s']),float(row['reported_s'])
    for label,target in [('ratio_0.8',.8),('parity',1)]:
        noise=float(row['noise_at_'+label+'_pa']);first=float(row['first_frame_at_'+label+'_s'])
        assert abs(fit_risk(.25,noise,a,b)[2]-target)<2e-12
        assert abs(fit_risk(first,300,a,b)[2]-target)<2e-12
    print('cell, ratios 2000Pa / at first=1s',row['cell'],fit_risk(.25,2000,a,b)[2],fit_risk(1,300,a,b)[2])
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/'in.csv'
    for label,body,rc in [('duplicate','hold_s,stress_pa,stress_pa\n0,9000,0\n1,7000,0\n2,4000,0\n3,3000,0\n',2),
                          ('extra','hold_s,stress_pa\n0,9000,0\n1,7000\n2,4000\n',2),
                          ('metadata','batch, STRESS_PA ,HOLD_S\na,9000,0\nb,7000,1\nc,4000,2\nd,3000,3\n',0)]:
        path.write_text(body)
        p=subprocess.run([sys.executable,'-B','relax.py','fit',str(path),'--strain','.01','--duration','.12','--taus','.3','2'],capture_output=True,text=True)
        print('CLI',label,p.returncode,p.stderr.strip().splitlines()[-1:] or json.loads(p.stdout)['n'])
        assert p.returncode==rc and 'Traceback' not in p.stderr
print('sensitivity rows, max absolute difference',len(rows),maxerr)
PY
```
