# P01 方法与实现独立复验

2026-12-01 UTC，评审人 /root/methods。冻结提交 `61d4e7750b1cc2af7562565d5b5b0096c692e9dc`，项目 `section-sphere-inversion--228c491e5f--p01`。复验环境 CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0。`confidence.py` SHA-256 为 `02b49284474c15164af65bdb21ce1bfb51362962b4d8b513ffc32b85c08e8ce0`，`exact_risk.py` 为 `d97ad32c1f8d680127aea875c2f602be3091a19013097212fd1075ae72f2c034`。

**初评问题已闭环。** 在原压力条件 b/a=1.000001、p=0.5、n=200 下，Wilson 覆盖率仍为 86.8080%，新版补充报告 Clopper–Pearson 的实际覆盖率 99.0932%。两者出现模型交集为空的概率分别为 0.90681%、0.041843%。通过真实 `infer` 入口分别送入 200 个观测、尾数 0、2、3。相应双区间状态为“两者可兼容”“仅精确区间可兼容”“两者均为空”。空交集返回 null，输出同时保留原始 q 区间与模型上界；README 对正确模型也可能出现空集的解释符合该反例。

独立以 SciPy Beta 分位数计算 n=200 与 800 的全部 1002 个可能尾数的精确区间，任一端点的最大绝对差为 1.35×10⁻¹⁴ 以下。以 SciPy 的二项 PMF 对 14 个注册或探索性设定全支持集加权，复核两种 RMSE、零尾概率、两种覆盖率与空集频率。四个登记理论比为 0.15522、0.28635、0.06332、0.10971。p=0.0001 的稀有大球条件下 Wilson 覆盖约 87.0609%，准确区间约 99.1253%。两个偏差抵消条件下总体比为 1.12690、1.11869，核算与新增表相符。研究结论限定于使用阈值统计量的两档粒径模型，未测完整剖面似然效率。

## 复现记录

在冻结项目目录运行。10 项 unittest 通过。重建正式研究文件与初评版逐字节一致。`exact-risk.csv` 逐字节重建。下列临时路径供本次核验使用，可替换为空目录。

```sh
export PYTHONDONTWRITEBYTECODE=1
python3 -B -m unittest -q
python3 -B spheres.py study --out /tmp/methods-228c491e5f/p01-c
diff -qr evidence/study /tmp/methods-228c491e5f/p01-c
python3 -B exact_risk.py --out /tmp/methods-228c491e5f/p01-c-risk.csv
cmp evidence/exact-risk.csv /tmp/methods-228c491e5f/p01-c-risk.csv
```


## 独立复算及原反例命令

在同一目录执行。

```sh
python3 -B - <<'PY'
from pathlib import Path
import csv,sys,math,subprocess,json,tempfile
import numpy as np
from scipy.stats import beta,binom
sys.path.insert(0,str(Path.cwd()))
import confidence
cases=list(csv.DictReader(open('evidence/exact-risk.csv')))
endpoints={}; maxerr=0.
for n in (200,800):
    k=np.arange(n+1); lo=np.r_[0,beta.ppf(.025,k[1:],n-k[1:]+1)]
    hi=np.r_[beta.ppf(.975,k[:-1]+1,n-k[:-1]),1.]
    endpoints[n]=lo,hi
    actual=np.array([confidence.exact_binomial(int(i),n) for i in k])
    maxerr=max(maxerr,np.max(abs(actual-np.stack([lo,hi],axis=1))))
assert maxerr<1e-12
for row in cases:
    n=int(row['n']); b,p=float(row['ratio']),float(row['fraction'])
    k=np.arange(n+1); t=math.sqrt((b-1)*(b+1))/b
    q=p*b*t/(1-p+p*b); probs=binom.pmf(k,n,q)
    w=np.minimum(1,k/(n*t)); est=w/(b*(1-w)+w)
    dual,naive=(math.sqrt(probs@(z-p)**2) for z in (est,k/n))
    lo,hi=endpoints[n]
    z=1.959963984540054
    wcoverage=probs[abs(k-n*q)<=z*math.sqrt(n*q*(1-q))].sum()
    wempty=probs[k>n*t+z*math.sqrt(n*t*(1-t))].sum()
    for fld,val in dict(dual_rmse=dual,naive_rmse=naive,exact_coverage=probs[(lo<=q)&(q<=hi)].sum(),
                        exact_empty_probability=probs[lo>t].sum(),wilson_coverage=wcoverage,
                        wilson_empty_probability=wempty,prob_zero=probs[0]).items():
        assert abs(float(row[fld])-val)<2e-12,(row['case'],fld,val)
    if naive: assert abs(dual/naive-float(row['rmse_ratio']))<2e-12
    else: assert row['rmse_ratio']==''
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/'in.csv'
    for k,expected in [(0,('compatible','compatible')),(2,('empty_model_intersection','compatible')),
                       (3,('empty_model_intersection','empty_model_intersection'))]:
        path.write_text('profile_radius\n'+'1.0000005\n'*k+'0.5\n'*(200-k))
        a=json.loads(subprocess.check_output([sys.executable,'-B','spheres.py','infer',str(path),
                                              '--small','1','--large','1.000001']))
        for key,state in zip(('wilson95','clopper_pearson95'),expected):
            v=a['intervals'][key]; assert v['status']==state
            assert (v['fraction'] is None)==(state=='empty_model_intersection')
            assert len(v['observed_q_interval'])==2
        print('k, Wilson/CP',k,expected)
print('verified cases, maximum CP endpoint error',len(cases),maxerr)
PY
```
