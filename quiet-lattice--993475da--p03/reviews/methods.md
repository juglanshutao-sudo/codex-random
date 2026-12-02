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
