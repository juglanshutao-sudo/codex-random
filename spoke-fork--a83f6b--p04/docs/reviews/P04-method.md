# P04 Spoke Fork — 方法与实现独立审查

批次 20261202-a83f6b，审查人为 method，审查对象为 1d7701fe6cff2b611b64efdaabc54f844fd22a2c。git archive 提取发布树，CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0、OpenBLAS 单线程。核对 README、事前协议、spoke.py、study.py、模型测试、原始频谱及支承数据。

**结论：通过。** 三种估计器共享谱，分别仅使用规定个数的阶次以及已知跨距、线密度。访问估计函数签名与调用路径，在预测阶段未读取真张力或刚度。用标准设计矩阵最小二乘重做 20,763 组谱的双阶、四阶拟合，参数最大相对差 6.01×10⁻¹¹。主张力误差比值 0.15284222；刚度四阶与双阶达标计数分别为 6,764 与 4,151，分母均为 6,912。按几何等权；有标签错误与模型失配时保留其结果。该单阶、双阶和四阶比较的观测数量不同，结论只针对给定观测预算和模型。

**独立物理反证。** 另从常系数四阶微分方程解推导三种边界的特征行列式，以 Brent 求根求解每个最终网格的五阶频率，不调用 FEM 或项目内解析模型。设 b 为无量纲波数，a²=b²+TL²/D。单端固支有 b cos(b) tanh(a) − a sin(b)=0，双端固支有 2ab[sech(a)−cos(b)] +(a²−b²)tanh(a)sin(b)=0。27 个几何 × 3 种端部 × 5 个频率的 405 项对照，简支、单端固支、双端固支最大相对误差分别为 7.62×10⁻⁷、1.36×10⁻⁶、2.64×10⁻⁶，均低于协议的 0.1% 网格阈值。另对输出残差重计：漏第二阶超过阈值 27/27；正确阶次里从无噪到三档扰动依次为 0/27、0/6912、0/6912、4014/6912；双固支和单固支均为 0/27。四项原有单元测试通过。未发现需要移交的数值模型或统计缺陷。现场录音、实验标定和其他材质等仍超出本次审核，报告已标明。

将下列独立参考程序保存为 /tmp/method_p04.py，运行 `OPENBLAS_NUM_THREADS=1 python -B /tmp/method_p04.py` 和 `OPENBLAS_NUM_THREADS=1 python -B -m unittest -q`。实测输出：

```text
boundary roots: 405 FEM frequencies; maximum relative errors pinned 7.62e-07, mixed 1.36e-06, clamped 2.64e-06
20763 raw spectra refit; max relative parameter discrepancy 6.01e-11; H1 0.15284222; H2 [6764, 4151] / 6912
Ran 4 tests ... OK
```

<details>
<summary>独立参考程序</summary>

```python
import csv, gzip, json, math
from pathlib import Path
import numpy as np
from scipy.optimize import brentq
p=Path('results'); truth={r['case']:r for r in csv.DictReader((p/'truth.csv').open())}
sup=list(csv.DictReader((p/'supports.csv').open())); err=[0.,0.,0.]
for row in sup:
    c=truth[row['case']]; L,mu,T,D=(float(c[k]) for k in ('L_m','mu_kg_m','true_t_N','true_d_Nm2'))
    lam=T*L*L/D
    s=['pinned','left_clamped','both_clamped'].index(row['support'])
    def boundary(b):
        a=math.sqrt(b*b+lam)
        if s==1: return b*math.cos(b)*math.tanh(a)-a*math.sin(b)
        return 2*a*b*(1/math.cosh(a)-math.cos(b))+lam*math.tanh(a)*math.sin(b)
    for j in range(1,6):
        b=j*math.pi if s==0 else brentq(boundary,j*math.pi+1e-5,(j+1)*math.pi-1e-5)
        exact=math.sqrt(D/mu)*b*math.sqrt(b*b+lam)/(2*math.pi*L*L)
        err[s]=max(err[s],abs(float(row[f'f{j}_Hz'])/exact-1))
assert max(err)<.001
with gzip.open(p/'spectra.csv.gz','rt') as f: raw=list(csv.DictReader(f))
metrics=list(csv.DictReader((p/'metrics.csv').open())); primary=[]; worst_diff=0
for row in raw:
    c=truth[row['case']]; L,mu,T,D=[float(c[k]) for k in ('L_m','mu_kg_m','true_t_N','true_d_Nm2')]
    f=np.array([float(row[f'f{j}_Hz']) for j in range(1,5)]); j=np.arange(1,5); y=4*mu*L**2*(f/j)**2
    assert math.isclose(float(row['string_t_N']),y[0],rel_tol=1e-14)
    values={}
    for method,n in [('two',2),('four',4)]:
        X=np.column_stack((np.ones(n),j[:n]**2)); t,cx=np.linalg.lstsq(X,y[:n],rcond=None)[0]; d=cx*L*L/np.pi**2
        for v,k in [(t,'t_N'),(d,'d_Nm2')]:
            vs=float(row[f'{method}_{k}']); worst_diff=max(worst_diff,abs(v-vs)/max(1e-12,abs(vs)))
        values[method]=[abs(t/T-1),abs(d/D-1)]
    if float(row['amplitude'])==.005: primary.append((abs(y[0]/T-1),values['four'][0],values['four'][1],values['two'][1]))
assert worst_diff<1e-8
pairs=np.array(primary); ratio=np.median(pairs[:,1])/np.median(pairs[:,0]); hits=(pairs[:,2:]<=.10).sum(axis=0)
decision=json.loads((p/'decisions.json').read_text()); assert abs(ratio-decision['h1_ratio'])<1e-12 and tuple(hits)==(decision['h2_four_hits'],decision['h2_two_hits'])
print(f'boundary roots: {len(sup)*5} FEM frequencies; maximum relative errors pinned {err[0]:.3g}, mixed {err[1]:.3g}, clamped {err[2]:.3g}')
print(f'{len(raw)} raw spectra refit; max relative parameter discrepancy {worst_diff:.3g}; H1 {ratio:.8f}; H2 {hits.tolist()} / {len(primary)}')
```

</details>
