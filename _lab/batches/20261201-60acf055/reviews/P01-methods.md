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
