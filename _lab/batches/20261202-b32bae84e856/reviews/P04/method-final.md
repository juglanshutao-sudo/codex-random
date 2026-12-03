# P04 独立方法评审 B｜零宽判据与共用量尺误差

**审查对象**　V3 提交 `205a1328ba2c4fd500931e969853110ac04c05fa`，项目树 `fbab6f8ab2a2b79791843182802ae237e9ed5aae`。评审基于独立临时目录中的归档，未改动产品源码。V1 原问题见同目录 `method-v1.md`。

**通过。** V1 的零宽固定几何区间冲突已关闭。V3 的共用与独立尺度对照保持相同边际范围，独立极值计算重现了已报告的差异。

17 项测试全部通过。重建的图表及数值输出共 9 份，全部与 evidence/ 逐字节相同。主结果仍为小直径比组 Stokes 与五次截断式中位绝对误差 63.5731%、4.589033581879987%；强限域组 5/5 行修正误差超过 100%。对于原 V1 反例 λ=0.028 及两项半宽为零，依次用模型对应 k 的前一个浮点、k 本身、后一个浮点测试，纵向及矩形一致性分别同时为 false、true、false；固定模型 k 时两个比值端点均为 1。

设同一量尺乘子 s 同时作用于 d、D、L，则 d/D 不变，d²F(d/D)/L 乘以 s。独立误差对照保留三个尺寸各自的 ±1% 边际端点，只放开共同乘子约束。另用五次多项式的全部根求出 d 的内部驻点比值 0.441579119803、0.655524475811、0.904484365997，结合 D、L 两端点遍历。12 行几何、共 48 个共享或独立端点的最大绝对差为 2.22×10⁻¹⁵（相对名义黏度比）。独立与共享区间宽度比范围 3.0004000400–4.6449401089。再自设共享误差 7% 并保留教学例全部六项私有公差，独立计算得到 [0.9618826427492125,1.2530488793399799] Pa·s，CLI 为 [0.9618826427492123,1.2530488793399797]。按表列比值分组时小组 3 行、中位 4.58903%；按实际几何比分组时小组 2 行、中位 3.63191%。这些公差作为敏感性假设使用，文献数据没有提供三种尺寸实际共用量尺的记录。

## 隔离复验命令

在仓库根目录执行后进入项目临时目录。Python 3.12.14。

```sh
rev=205a1328ba2c4fd500931e969853110ac04c05fa
git rev-parse "$rev:tube-fall--b32bae--p04"
review_tmp=$(mktemp -d)
git archive "$rev:tube-fall--b32bae--p04" | tar -x -C "$review_tmp"
cd "$review_tmp"
python -B test_physics.py
python -B reproduce.py --out fresh
```

## 独立探针

在同一临时目录执行，使用公开入口和归档原始数据。

```sh
python -B - <<'PY'
import math,csv,json,subprocess,sys,itertools
from pathlib import Path
from statistics import median
import numpy as np
def run(*args): return json.loads(subprocess.check_output([sys.executable,'run.py',*args]))
def f(r): return 1-2.10444*r+2.08877*r**3-.94813*r**5
k=1/f(.028)
for val in [math.nextafter(k,-math.inf),k,math.nextafter(k,math.inf)]:
    z=run('row','.028','--k',str(val),'--ur','0','--uk','0')
    print('edge',val,z['faxen_in_k_interval'],z['faxen_box_contains_one'],z['faxen_ratio_box_lo'])
# Independently find all real stationary ratios of d² F(d/D).
roots=sorted(float(x.real) for x in np.roots([-7*.94813,0,5*2.08877,0,-3*2.10444,2]) if abs(x.imag)<1e-12 and 0<x.real<1)
def extrema(d,D,L):
    vals=[]
    for diam,length in itertools.product(D,L):
        all_d=[*d,*[r*diam for r in roots if d[0]<r*diam<d[1]]]
        vals += [z*z*f(z/diam)/length for z in all_d]
    return min(vals),max(vals)
pub=list(csv.DictReader(open('data/phetmatsri_2013.csv')))
results=list(csv.DictReader(open('evidence/scale_and_rounding.csv')))
worst=0; ratios=[]
for a,z in zip(pub,results):
    d,D=float(a['d_mm']),float(a['D_mm']); base=d*d*f(d/D)
    indep=extrema((.99*d,1.01*d),(.99*D,1.01*D),(.99,1.01))
    checks=[(.99,float(z['shared_faxen_mu_ratio_lo'])),(1.01,float(z['shared_faxen_mu_ratio_hi'])),(indep[0]/base,float(z['independent_faxen_mu_ratio_lo'])),(indep[1]/base,float(z['independent_faxen_mu_ratio_hi']))]
    worst=max(worst,max(abs(x-y) for x,y in checks))
    ratios.append((indep[1]-indep[0])/(base*.02))
print('12 geometry extreme max err',worst,'width ratios',min(ratios),max(ratios),'stationary',roots)
# Mix shared error with private errors and an explicit near-contact comparison.
doc=json.loads(Path('examples/lab_interval.json').read_text());doc['common_length_scale_halfwidth']=.07
Path('own.json').write_text(json.dumps(doc));z=run('measure','own.json')
d=(1.98,2.02); D=(11.8,12.2); length=(29.5,30.5); g=9.80665*.001/18
bl,bh=extrema(d,D,length)
m=[.93*bl*g*((2400-10)-(1250+4))*(20-.2),1.07*bh*g*((2400+10)-(1250-4))*(20+.2)]
print('mixed private and shared',m,z['input_box_bounds']['faxen_Pa_s'])
assert np.allclose(m,z['input_box_bounds']['faxen_Pa_s'],atol=1e-13,rtol=0)
for key in ['lambda','d_mm']:
    group=[]
    for a in pub:
        ratio=float(a['lambda']) if key=='lambda' else float(a['d_mm'])/float(a['D_mm'])
        if ratio<=.31: group.append(100*abs(float(a['k'])*f(ratio)-1))
    print('small group',key,len(group),median(group))
PY
```
