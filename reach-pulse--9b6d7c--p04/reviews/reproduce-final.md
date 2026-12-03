# P04 独立复现与反例终验

十进制上下端点的原误报已消除。用级联传递函数从冻结输入独立复算了新算例的全部 64 个流量点及窗口指标。

批次 20261202-9b6d7c。评审任务 `/root/review_reproduce`。从提交 `e761d4ac22549651ac87c1efd7030c8474753537` 的项目树 `e38affad5509876a43d68acf906c8ec72f90560a` 通过 git ls-tree 和 git cat-file 逐个导出到同一空临时根目录。Linux 6.18.64 x86_64，Python 3.12.14。独立数值验证环境另有 NumPy 2.3.5、SciPy 1.17.0、SymPy 1.14.0。

## 复验与独立观察

对 V1 的 K=1.5、X=0.3、d=2.1 与 K=3、X=0.1、d=0.6 原例，V3 均返回 positive_for_every_event=true、离散最小值 0。d=2.10000001 仍正确报带外和第三步负值。另在上端点 2.1 的两侧减、加 10⁻²⁵ h，用十进制字符串经 CSV 和 CLI 传入，带内、端点、带外依次返回 true、true、false。只有最后一项报第三步严格负值，三个超阈负值栏均为空。由摘要重建有理数步长与输入三组逐一相等。旧报告中的独立多峰方程组、连续数值积分误差仍分别小于 5×10⁻¹⁶ 和 2×10⁻¹⁵ m³/s。

为检验级联时的初态和局部入流，我将各子段的传递函数写成 (a+bz)/(1−cz)。减去 2200 cfs 的初始稳态，用二项式展开计算其 N 次幂的脉冲响应，直接与上游入流扰动卷积，再加稳态及出口 LOCAL。全程以有理数计算，不依赖项目的逐段时间递推。与四种 N 的 16 个出版算例输入点（共 64 点）逐一比较，最大绝对偏差 1.10×10⁻¹¹ cfs。用梯形权重复算的四个体积百分比和各项峰值、RMSE、对 HEC‑1 最大差均在 10⁻⁹ 内吻合。两段的实测 RMSE 为 1316.767 cfs、对出版值最大差 3.970 cfs；三段峰值 29107.233 cfs，误差 7.233 cfs，实测 RMSE 为 1410.377 cfs。

12 项单测通过。新 HEC‑1 两表、V2 边界表及三张合成试验表均与冻结件逐字节一致。本项独立复算以项目归档输入表为起点，核查了程序与数值，不另对出版物的抄录做文本校勘。

## 复跑命令

在冻结项目目录执行以下命令。

```sh
python -B -m unittest -q
python -B experiment.py ../out04
python -B boundary.py ../bounds04.csv
python -B benchmark.py ../new04
```

在项目的同级目录保存并运行下面的 `final04.py`。命令为 `OPENBLAS_NUM_THREADS=1 python -B final04.py`。V1 独立反例脚本和原始失败值另见 [初评](reproduce-v1.md)。

```python
import csv, math, pathlib
from fractions import Fraction as F
base=pathlib.Path(__file__).parent
rows=list(csv.DictReader(next(base.glob('*--p04/examples/hec1-example5.csv')).open()))
inlet=[F(r['inflow_cfs']) for r in rows]; local=[F(r['local_cfs']) for r in rows]
pub=[F(r['hec1_outflow_cfs']) for r in rows]; obs=[F(r['observed_cfs']) for r in rows]
scores=list(csv.DictReader((base/'new04/hec1-scores.csv').open()))
traces=list(csv.DictReader((base/'new04/hec1-traces.csv').open()))
for line in scores:
 n=int(line['subreaches'])
 d=F(12);K=F('21.558')/n;X=F('.018');D=d+2*K*(1-X)
 a,b,c=(d-2*K*X)/D,(d+2*K*X)/D,(2*K*(1-X)-d)/D
 # Coefficients of ((a+b*z)/(1-c*z))**n; start from perturbations around the steady inlet.
 h=[sum(math.comb(n,j)*a**(n-j)*b**j*math.comb(n+s-j-1,s-j)*c**(s-j) for j in range(min(s,n)+1)) for s in range(len(inlet))]
 out=[inlet[0]+sum(h[j]*(inlet[i-j]-inlet[0]) for j in range(i+1)) for i in range(len(inlet))]
 pred=[u+v for u,v in zip(out,local)];e=[u-v for u,v in zip(pred,obs)]
 ref=[r for r in traces if int(r['subreaches'])==n]
 err=max(abs(float(v)-float(r['with_local_cfs'])) for v,r in zip(pred,ref))
 assert err<1e-10 and d==F(line['dt_h'])
 assert (2*K*X<=d<=2*K*(1-X))==(line['every_stage_positive']=='True')
 weights=[F(1,2)]+[1]*(len(e)-2)+[F(1,2)]
 ve=100*sum(a*b for a,b in zip(weights,e))/sum(a*b for a,b in zip(weights,obs))
 rmse=math.sqrt(sum(v*v for v in e)/len(e));peak=max(pred)
 worst=max(abs(u-v) for u,v in zip(pred,pub))
 assert max(abs(x-float(line[key])) for x,key in [(float(ve),'volume_error_pct'),(rmse,'rmse_observed_cfs'),(float(worst),'max_abs_diff_hec1_cfs'),(float(peak),'predicted_peak_cfs')])<1e-9
 print('N',n,'max sample diff',err,'RMSE',round(rmse,3),'pub max',round(float(worst),3),'peak',round(float(peak),3),'V%',round(float(ve),4))
```
