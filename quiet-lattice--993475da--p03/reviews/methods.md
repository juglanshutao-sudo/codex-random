# P03 独立方法与实现评审

评审任务 `/root/research_methods`，轮次 V1，源代码及归档数据版本 `864d26c6623eff7aba84551ccb30f66187b8d600`。审阅了 `quiet_lattice.py`、`protocol.txt`、`README.md`、`evidence/probe.py` 及逐试验与汇总结果。评审环境为 Linux、Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0。SciPy 仅用于此次独立 KS 交叉核对。

**判定**　注册幅度、试验和 DC 指标的数值证据通过。PCM 转移函数在一个可由 CLI 触发的半格邻点上编码错误，需要 P03 修正并独立复验。

**方法**　重建振幅、种子和 144 个音调条件，采用显式复指数投影独立核对 1–9 次谐波，按半格边界判定编码和溢出。总误差功率一致，每个频率功率与归档的最大差为 3.56×10⁻¹⁵ LSB²，每一行饱和计数一致。17 个减性抖动 DC 组与 SciPy 经验分布函数检验值的最大差为 3.71×10⁻¹⁷。各算法共享第一组随机数，确定性基线重复出现只重复同一个功率，平均功率再取 dB 的顺序符合协议。有限相干记录的频点仍含随机噪声，正文有说明。联合 H1 的失败应保留。

**发现**　输入 `trial --dc 0.49999999999999994` 是 0.5 正下方的相邻 float64 数。按约定的最近格点、平局向上，普通 PCM 应输出 0。代码使用 `floor(x + 0.5)`，中间的浮点加法舍入为恰好 1，导致该 DC 的普通 PCM 全部输出 1。对三个方法输入零抖动，用低一 ULP、精确半格及高一 ULP 的三联样本均得到 [1,1,1]，独立边界参照为 [0,1,1]。注册矩阵的独立重算未发现该错误改变其汇总。

**复验标准**　对支持量程内的编码器，将已计算的 x 加抖动值和相邻半格阈值直接比较，或采用同样可靠的处理。在半格及两边各一个可表示邻点、正负边界和溢出边界增加针对性核对。

## 实际检查命令与输出

以下命令在上述提交的项目目录运行，输出随后保留。

```bash
OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python - <<'PY'
import csv
from statistics import mean
import numpy as np
from scipy.stats import kstest
from quiet_lattice import *
ts=list(csv.DictReader(open('evidence/tone-trials.csv')))
ii=np.arange(SIZE)
tapers=np.exp(2j*np.pi*np.arange(1,10)[:,None]*TONE_BIN*ii/SIZE)
mx=total=clipped=0
for r in ts:
    level,i,m=float(r['level_lsb']),int(r['trial']),r['method']
    x=level*np.sin(2*np.pi*TONE_BIN*ii/SIZE+0.123)
    u,v=draws(SEED,i)
    w=x if m=='plain' else x+u if m=='sub' else x+(u+v)
    f=np.floor(w); raw=f+(w>=f+.5)
    e=np.clip(raw,-128,127)-(u if m=='sub' else 0)-x
    bins=2*np.abs(tapers@e/SIZE)**2
    powers=np.array([float(r['fundamental_power'])]+[float(r[f'h{k}_power']) for k in range(2,10)])
    mx=max(mx,np.max(abs(bins-powers)))
    total=max(total,abs(float(r['error_power'])-np.mean(e**2)))
    clipped += np.count_nonzero((raw<-128)|(raw>127)) != int(r['saturated'])
print('independent tone cells; max errors in lines and total; saturation count mismatches',len(ts),mx,total,clipped)
rs=list(csv.DictReader(open('evidence/dc-pooled.csv')))
gap=[]
for r in rs:
    if r['method']!='sub': continue
    x=float(r['offset_lsb'])
    samples=[]
    for i in range(TRIALS):
        u,_=draws(SEED,i); w=x+u
        f=np.floor(w); samples.extend(f+(w>=f+.5)-u-x)
    d=kstest(samples,'uniform',args=(-.5,1),method='asymp').statistic
    gap.append(abs(d-float(r['uniform_ks'])))
print('independent subtractive KS, offsets, max difference:',len(gap),max(gap))
x=np.array([np.nextafter(.5,-np.inf),.5,np.nextafter(.5,np.inf)])
z=np.zeros_like(x)
for m in METHODS: print('half-cell neighbors',m,quantize(x,m,z,z)[0].tolist())
print('reference',(np.floor(x)+(x>=np.floor(x)+.5)).tolist())
PY
```

```text
independent tone cells; max errors in lines and total; saturation count mismatches 144 3.559652572704408e-15 0 0
independent subtractive KS, offsets, max difference: 17 3.707971429900425e-17
half-cell neighbors plain [1, 1, 1]
half-cell neighbors tpdf [1, 1, 1]
half-cell neighbors sub [1, 1, 1]
reference [0.0, 1.0, 1.0]
```

## V3 独立复验通过

评审任务 `/root/research_methods`。冻结提交 `17bb76dd1bba3a5c1da4ecf7edd6aff014cd36e0`。复查编码器、`diagnostics.py`、`test_diagnostics.py`、轮次说明、复数系数和三张诊断汇总/试验表。V1 的半格邻点错误已关闭。以精确有理数对 260 个正负半格、各自两个相邻浮点数和三种编码方式核验，共 2,340 个编码均正确。

我由全部 3,456 个复数系数显式求每对不同试验的内积，重新得到相干分量。原数据按试验跨记录长度配对，各长度内的不同试验采用独立流。三组另选试验逐点独立生成波形，以直接复指数投影对照 FFT；最大系数差为 6.23×10⁻¹⁴ LSB 以下。六个抖动条件的随机分量相对于八频点理论地板的最大偏差为 4.83%。另从相同整数编码独立解码全部 576 个同步、延迟和替换试验，均方误差逐项吻合。对 12 个汇总条件重新按分数部分的两点概率计算理论值，均与归档一致。相干分量在有限重复下允许为负，配对长度也不能当成三轮独立试验。运行 `python -m unittest discover -v` 通过 3 项。

<details>
<summary>从冻结提交的项目目录重放本轮独立核验</summary>

```bash
OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python - <<'PY'
import csv
from collections import defaultdict
from fractions import Fraction as F
from math import floor
import numpy as np
from quiet_lattice import quantize

def rows(name):
    with open('evidence/'+name+'.csv') as f:return list(csv.DictReader(f))
def reference(x):
    return min(127,max(-128,floor(F(float(x))+F(1,2))))
xs=np.array([x for b in (i+.5 for i in range(-130,130)) for x in (np.nextafter(b,-np.inf),b,np.nextafter(b,np.inf))])
z=np.zeros_like(xs)
for m in ('plain','sub','tpdf'):
    assert np.array_equal(quantize(xs,m,z,z)[0], [reference(x) for x in xs])
print('exact-rational half-cell and neighbor codes',len(xs)*3)
coeff=defaultdict(lambda:np.zeros((48,8),dtype=complex))
for r in rows('line-coefficients'):
    coeff[int(r['n']),r['method']][int(r['trial']),int(r['harmonic'])-2]=complex(float(r['real_lsb']),float(r['imag_lsb']))
max_pair=max_floor=max_proj=0.; sum_rows=rows('length-summary')
for r in sum_rows:
    n,m=int(r['n']),r['method']; w=coeff[n,m]
    g=(w@w.conj().T).real; total=np.diag(g).mean()
    coherent=g[~np.eye(48,dtype=bool)].mean()
    max_pair=max(max_pair,abs(coherent-float(r['coherent_power'])))
    assert abs(total-float(r['bin_power']))<1e-15
    if m!='plain':
        floor8=(4 if m=='tpdf' else 4/3)/n
        max_floor=max(max_floor,abs((total-coherent)/floor8-1))
        assert abs(floor8-float(r['analytic_floor']))<1e-16
        dB=10*np.log10(np.mean(abs(coeff[n,'plain'])**2)*8/total)
        assert abs(dB-float(r['reduction_db']))<1e-12
print('complex bin coefficients',sum(w.size for w in coeff.values()),'max pair-estimate difference',max_pair,'max random-floor relative gap',max_floor)
base=16384; t=np.arange(base)
x=2.25*np.sin(2*np.pi*503*t/base+.123)
planes=np.exp(-2j*np.pi*np.arange(2,10)[:,None]*503*t/base)
for trial in (0,24,47):
    rng=np.random.Generator(np.random.PCG64(np.random.SeedSequence([993475,3003,trial])))
    u,v=rng.uniform(-.5,.5,(2,base*4)); previous=rng.uniform(-.5,.5)
    for n in (base,2*base,4*base):
        xx=np.tile(x,n//base)
        for m in ('plain','sub','tpdf'):
            shifted=xx if m=='plain' else xx+u[:n] if m=='sub' else xx+(u[:n]+v[:n])
            lower=np.floor(shifted); code=lower+(shifted>=lower+.5)
            e=code-(u[:n] if m=='sub' else 0)-xx
            projection=planes@e.reshape(-1,base).sum(axis=0)*np.sqrt(2)/n
            max_proj=max(max_proj,np.max(abs(projection-coeff[n,m][trial])))
print('independent complex projection max difference, trials 0/24/47',max_proj)
sync=rows('sync-trials'); max_prediction=max_empirical=0.
for r in rows('sync-summary'):
    label,decoder=r['source'],r['decoder']
    empirical=np.mean([float(a['error_power']) for a in sync if (a['source'],a['decoder'])==(label,decoder)])
    xx={'dc_0':np.array([0.]),'dc_quarter':np.array([.25]),'dc_half':np.array([.5]),'sine':x}[label]
    low=np.floor(xx); q=xx-low
    theory=1/12 if decoder=='synced' else np.mean((1-q)*(low-xx)**2+q*(1+low-xx)**2)+1/12
    assert abs(empirical-float(r['error_power']))<1e-15
    max_prediction=max(max_prediction,abs(theory-float(r['theory_error_power'])))
    max_empirical=max(max_empirical,abs(theory-empirical))
print('alignment cells',len(sync),'max prediction recomputation / empirical difference',max_prediction,max_empirical)
srows={(int(r['trial']),r['source'],r['decoder']):float(r['error_power']) for r in sync}
delta=0.
for i in range(48):
    rng=np.random.Generator(np.random.PCG64(np.random.SeedSequence([993475,3003,i])))
    u,v=rng.uniform(-.5,.5,(2,base*4))[:,:base]
    late=np.r_[rng.uniform(-.5,.5),u[:-1]]
    for label,source in [('dc_0',0.),('dc_quarter',.25),('dc_half',.5),('sine',x)]:
        w=source+u; floorw=np.floor(w); code=floorw+(w>=floorw+.5)
        for decoder,undo in [('synced',u),('late_one',late),('independent',v)]:
            measured=np.mean((code-undo-source)**2)
            delta=max(delta,abs(measured-srows[i,label,decoder]))
print('independent sample-domain decoder trials',len(srows),'max error',delta)
assert delta<1e-14 and max_proj<1e-12
PY
```

```text
exact-rational half-cell and neighbor codes 2340
complex bin coefficients 3456 max pair-estimate difference 1.734723475976807e-18 max random-floor relative gap 0.048294681577044196
independent complex projection max difference, trials 0/24/47 6.220518690110798e-14
alignment cells 576 max prediction recomputation / empirical difference 0.0 0.00045594490192260584
independent sample-domain decoder trials 576 max error 0.0
```

</details>
