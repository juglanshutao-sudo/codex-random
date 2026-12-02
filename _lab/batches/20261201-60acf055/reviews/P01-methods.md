# P01 方法与实现独立审查

审查任务 `/root/methods`，作者 `/root/p01`。检查冻结 V1 `85feba83eac56d6c18ed7150d94cbb63836bbbd6`。对照批次 proposals.json P01 与 protocol.md 的等提案预算、平衡真值、两项偏差、总变差、截尾和边界条件。结论为主实验通过，通用阈值分类有一项可复现错误。

在冻结目录运行 `python3 -B -m unittest -v`，5 项通过。在 `evidence/study` 上运行下附脚本，运行命令为 `python3 -B /tmp/review-60-methods-p01/oracle.py /workspace/review60/V1-P01/evidence/study`。核对 48 个条件、15,408 条曲线，逐组从末次超带位置独立恢复全部三个时间。用周期环配分函数的对数导数求单位能量，所有平衡能量的最大差为 2.23×10⁻¹⁶。对零场热浴，给定两邻居的期望为两邻居自旋和乘 tanh(2βJ)/2。均匀选点后，总磁化期望每步乘 1−[1−tanh(2βJ)]/L。用此式核对全部热浴温度、步数及初态，最大差 5.67×10⁻¹⁵。两个更新核都计入拒绝或保留的提案，H1 主结论限于注册初态与有限观测窗。

**P01-M01 · 待修。** 实际运行 `python3 -B spin_window.py -L 5 --beta-j 0 --initial plus --epsilon .5 --steps 60 --out /tmp/review-60-methods-p01/plateau`，Metropolis 的 TV 输出 `>T`。该条件每步必随机翻一位，分母恒为 5 的有理数转移能独立传播概率。前五步 TV 为 31/32、27/32、21/32、17/32、1/2，随后到第 60 步全等于 1/2，故应在第 4 步持续入带。直接比较浮点 `value > eps` 可将舍入漂移报成整个窗口截尾。建议定义可复核的边界判定并报告误差或舍入约定，用精确基准回归，保留足够接近但仍在带外的反例。原始 0.05 的预设实验不受此例影响。

以下独立脚本保存为上列 `oracle.py` 可重放。

```python
import csv, gzip, math, sys
from collections import defaultdict
from fractions import Fraction as F
from pathlib import Path

data=Path(sys.argv[1])
key=lambda r: tuple(r[k] for k in ('length','beta_j','initial','kernel'))
with gzip.open(data/'curves.csv.gz','rt') as f:
    curves=defaultdict(list)
    for r in csv.DictReader(f): curves[key(r)].append(r)
energy_error=heatbath_error=0.
with (data/'summary.csv').open() as f: summary=list(csv.DictReader(f))
for r in summary:
    L,beta,init,k=key(r); L=int(L); b=float(beta); u=math.tanh(b)
    exact_e=-(u+u**(L-1))/(1+u**L)
    energy_error=max(energy_error,abs(exact_e-float(r['eq_energy'])))
    seq=curves[key(r)]
    for field,col in [('energy_bias','energy_t'),('magnetization_bias','magnetization_t'),('tv','tv_t')]:
        t=1+max((i for i,x in enumerate(seq) if float(x[field])>float(r['epsilon'])),default=-1)
        assert r[col]==(str(t) if t<len(seq) else '')
    if k=='heatbath':
        m0=float(seq[0]['magnetization'])
        decay=1-(1-math.tanh(2*b))/L
        for i,x in enumerate(seq):
            heatbath_error=max(heatbath_error,abs(m0*decay**i-float(x['magnetization'])))
print('rows,curves,energy_max_abs,heatbath_m_max_abs',len(summary),sum(map(len,curves.values())),energy_error,heatbath_error)
L=5; p=[F(0)]*(2**L-1)+[F(1)]; tv=[]
for i in range(61):
    tv.append(sum(abs(x-F(1,2**L)) for x in p)/2)
    p=[sum(p[s^(1<<j)] for j in range(L))/L for s in range(len(p))]
print('exact TV suffix',1+max(t for t,v in enumerate(tv) if v>F(1,2)), 'TV[0:5]',*[str(x) for x in tv[:5]], 'TV[60]',tv[-1])
```

## V3 最终方法复验

评审 `/root/methods`，冻结 SHA `b71cf88733037a25d983aa9c1e84e0d04638f445`。**通过；P01-M01 已关闭。** 在冻结目录运行 `python3 -B -m unittest -v`，8 项通过。原问题命令 `python3 -B spin_window.py -L 5 --beta-j 0 --initial plus --epsilon .5 --steps 60 --out /tmp/review-60-methods-p01/v3plateau` 现给 Metropolis TV=4。仅改 epsilon 并另选空目录，0.49999999999999994 得 >T，0.5000000000000001 得 4，符合上节逐构型有理数真值。对 V3 的 `evidence/study` 和 `evidence/extended` 分别重跑上节 oracle.py；48 个原条件、6 个长窗条件合计 19,614 个观测的入带时间均重现。

另在七自旋奇数环用 1011010 初态和 βJ=ln(2)/4，按条件**重置**所选自旋。两个邻居全正、异号或全负时置正概率分别为 2/3、1/2、1/3。下列脚本逐构型整数传播，23 个时点的平均能量、磁化与 V3 最多分别相差 8.33×10⁻¹⁷、5.56×10⁻¹⁷；独立关联函数检查器也在该案通过。该补充确实检验了正温、非平移对称初态的新方法。正温边界的近似保护带已明示为数值筛查，方法审查接受其保留不确定性的报告方式。运行命令为 `python3 -B /tmp/review-60-methods-p01/final.py /workspace/review60/V3-P01 /tmp/review-60-methods-p01/v3odd`；末个参数须为新目录。

```python
from fractions import Fraction as F
from pathlib import Path
import csv,gzip,math,subprocess,sys

src=Path(sys.argv[1]); dst=Path(sys.argv[2]); n=7; initial=0b1011010
subprocess.run([sys.executable,'-B',str(src/'spin_window.py'),'-L',str(n),'--beta-j',str(math.log(2)/4),'--initial','1011010','--steps','22','--out',str(dst)],check=True)
with gzip.open(dst/'curves.csv.gz','rt') as inp: obs=[r for r in csv.DictReader(inp) if r['kernel']=='heatbath']
sites=range(n); states=range(1<<n)
spin=lambda s,i: 2*((s>>(i%n))&1)-1
energy=[-sum(spin(s,i)*spin(s,i+1) for i in sites) for s in states]
mag=[sum(spin(s,i) for i in sites) for s in states]
mass=[int(s==initial) for s in states]; den=1; maxerr=[0.,0.]
for r in obs:
    for j,(field,measure) in enumerate([('energy',energy),('magnetization',mag)]):
        expected=F(sum(v*o for v,o in zip(mass,measure)),n*den)
        maxerr[j]=max(maxerr[j],abs(float(expected)-float(r[field])))
    result=[0]*len(mass)
    for s in states:
        for i in sites:
            yes=3+(spin(s,i-1)+spin(s,i+1))//2
            result[s|1<<i]+=mass[s]*yes
            result[s&~(1<<i)]+=mass[s]*(6-yes)
    den*=6*n; mass=result
assert len(obs)==23 and max(maxerr)<1e-12
print('odd spin exact conditional replacement, rows,max errors',len(obs),maxerr)
subprocess.run([sys.executable,'-B',str(src/'analytic_check.py'),str(dst)],check=True)
```
