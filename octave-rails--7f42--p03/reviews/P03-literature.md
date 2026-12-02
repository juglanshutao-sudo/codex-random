# P03 · 钢弦谱、调律比较及可证伪性

**结论：通过。** 登记的 18 个确定性条件中只有 9 个达标，低于 12 个的门槛。幅度权重改变结论，实验没有问听众偏好。

独立任务 `/root/review_literature/P03`，冻结提交 `9580ca95ecbbea14958a8a00cf356567782d260e`，在 `/tmp/preflight-lit-9580/octave-rails--7f42--p03` 副本复核。Linux x86_64、Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0。

## 参照

Gràcia 与 Sanz-Perela 从钉支条件推导含弯曲刚度的弦振动。把谱写作实际第一分音的倍数时，应除以 √(1+B)，项目照办。Shah 与 Välimäki 的高音区听音研究确实支持第一/第二分音匹配；Giordano 用实测谱与感觉不协和度估计整琴伸展，文中图 2 特别显示低音谱随阶数不规则。两项实测研究为二对一基线及真实谱差距提供了出处。这里的振幅乘积恰与两线解析信号平方包络的交叉项成正比，但对 Hz 残差取加权平方是另行定义的目标。不能将当前阈值换算为主观舒适或专业调律师判断。[弦频谱](https://arxiv.org/abs/1603.05516) · [高音匹配实验](https://research.aalto.fi/en/publications/automatic-tuning-of-high-piano-tones/) · [实测谱与感觉模型](https://doi.org/10.1121/1.4931439)

## 独立控制

命令 `python3 /tmp/preflight-lit-9580/research_controls.py octave`。以来自物理公式的六个谱线对重建目标，用有界一维数值最小化求解，独立对照闭式解；36 个折与参数组合的最大收益差距 0.000123 个百分点。直接把 `evidence/trials.csv` 中 3,024 行按基频、刚度、衰减、训练分组、种子组合，取 220 Hz，并排除 Bᵤ/Bₗ=4；对于每个三方法组独立检查 `multi_held <= 0.8*first_held and multi_held < tet_held`。奇数训练两种衰减分别为 9/9、0/9；加噪分别 207/216、0/216。偶数训练加噪为 191/216、7/216。交叉分组时固定基线可使用恰好在测试集的第一个分音，原文已经说明，故仅作敏感性。比例 4 下各 k 的无调律比值恒定，剔除零分母有解析依据。独立样本数不能取作全部频率、条件和种子的直积。

另作模型反例：固定弦长、弯曲项及线密度，改变张力，相同基频伸缩 s 下替换上音第 k 分音为 440k√([s²(1+Bᵤ)+Bᵤ(k²−1)]/(1+Bᵤ))。重复数值拟合，奇数训练仍 9/18，所有条件中最大的相对收益变化为 7.343 个百分点。此结果说明当前冻结 B 模型的阈值计数经这一项扰动仍成立，具体收益不宜精确外推。未实测琴弦、时间变化或听者。

## 可移植复算脚本

把以下代码另存为 review.py，执行 `python3 review.py /path/to/project-copy`。

```python
import csv, gzip, json, math, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
from scipy.optimize import brentq, minimize_scalar

def p(_):
    return Path(sys.argv[1])

def load(path):
    with (gzip.open(path,'rt') if path.name.endswith('gz') else path.open()) as f: return list(csv.DictReader(f))

def octave():
    k=np.arange(1,7)
    def calc(b,ratio,p,train,physical=False):
        L=440*k*np.sqrt((1+4*b*k*k)/(1+b)); upper=440*k*np.sqrt((1+ratio*b*k*k)/(1+ratio*b))
        w=(2*k*k)**(-p); tr=(k%2==train);te=~tr
        def U(s):
            return upper*s if not physical else 440*k*np.sqrt((s*s*(1+ratio*b)+ratio*b*(k*k-1))/(1+ratio*b))
        def E(s,ix):
            return math.sqrt(np.average((L[ix]-U(s)[ix])**2,weights=w[ix]))
        sf=brentq(lambda s:L[0]-U(s)[0],.5,1.5)
        sm=minimize_scalar(lambda s:E(s,tr),bounds=(.8,1.2),method='bounded',options={'xatol':1e-14}).x
        gain=(1-E(sm,te)/E(sf,te))*100
        return gain, gain>=20 and E(sm,te)<E(1.,te)
    rows=load(p(3)/'evidence/conditions.csv')
    for phys in [False,True]:
        x=[calc(float(r['b_low']),float(r['b_ratio']),float(r['decay']),int(r['train_fold']=='odd'),phys) for r in rows]
        print('tension-dependent' if phys else 'fixed B','pass odd',sum(y[1] for r,y in zip(rows,x) if r['train_fold']=='odd'),'even',sum(y[1] for r,y in zip(rows,x) if r['train_fold']=='even'), 'max gain discrepancy over all rows (pp)',max(abs(v[0]-float(r['gain_vs_first_pct'])) for r,v in zip(rows,x)))
    for fold in ['odd','even']:
        print(fold,'noisy p=.65/p=2', [sum(int(r['noisy_pass_of_24']) for r in rows if r['train_fold']==fold and float(r['decay'])==pp) for pp in [.65,2]])

octave()
```
