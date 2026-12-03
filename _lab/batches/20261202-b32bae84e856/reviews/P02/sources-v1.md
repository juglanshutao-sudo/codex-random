# P02 独立评审 A · 余角测速

**判定：需要修正并复验。** 无噪等价类以及预设 κ=12 的错圈率比较成立。两个合法输入暴露出半开窗判定和不同峰似然差的错误。

审查版本为 V1，提交 `9cc3d20bbbdddd8d12af172b06e40a76eff75e56`。评审者为独立的文献与科学结论评审 A，未参加实现。初审时产品和任务书对该提交的只读差异为空，复验时逐一用 Git blob ID 核实临时副本的 22 个文件。命令从项目目录执行。

## 来源、模型与实验

Li、Liang 与 Xia 的论文讨论有误差的模余数重建，其误差小于模数最大公约数四分之一的条件不能直接用作这个编码器的噪声界限。更贴近本文的既有结果是 Eyer 与 Bartholdi 对非均匀采样时刻差的最大公约数及谱窗周期的推导。本文有带符号的绝对余角和共用初相，因此两速度差的整数约束可直接从连续相位模型证明。若 aΔv、bΔv 都是整数，贝祖等式给出最小正重复周期 1/gcd(a,b)。这是已知采样原理的一个编码器应用。运行时的圆周余弦目标和半圈展开基线分别符合 SciPy 与 NumPy 文档。[Li 等原文](https://www.eecis.udel.edu/~xxia/LiLiangXia.pdf) · [Eyer 与 Bartholdi 原文](https://aas.aanda.org/articles/aas/pdf/1999/04/ds1574.pdf) · [von Mises 密度](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.vonmises.html) · [unwrap](https://numpy.org/doc/stable/reference/generated/numpy.unwrap.html)

核读 `exact.py`、`tach.py`、`experiment.py`、原始 `evidence/trials.csv.gz`。固定速度时用三支复相量之和的模最大化共同初相，避免重复使用中间角的差分噪声。导数的三个正弦项中最长间隔的权重为其余两个权重之和；在端点正弦取极值时三项无法恰好抵消，所以每个变号区间确实含根。按三次读数、八刻度、给定匀速和集中度的模拟，可用于比较采样设计。

```sh
python -B -m unittest -v
python -B - <<'PY'
import csv,gzip,numpy as np
from collections import defaultdict
g=defaultdict(dict)
for a in csv.DictReader(gzip.open('evidence/trials.csv.gz','rt')):
    if a['kappa']=='12':
        g[a['schedule']][int(a['trial'])]=abs(float(a['forced'])-float(a['speed']))>=1/16
d=np.array([int(g['4+4'][i])-int(g['3+5'][i]) for i in sorted(g['4+4'])])
print({s:sum(t.values()) for s,t in g.items()},d.mean(),np.quantile(np.random.default_rng(731).choice(d,(4000,len(d))).mean(axis=1),[.025,.975]))
PY
```

原有 8 项测试通过。每档 320 次强制回答的错误数为 241、169、100，配对差 0.440625，区间 [0.371875, 0.50625]。这组数据支持预设比较，仍不能将唯一似然峰解释成高速读数的置信保证。

## 两个独立反例

```sh
python -B - <<'PY'
from tach import fit
for case in [
    dict(times=[0,4,8],angles=[0,0,0],window=[1/12-1e-14,1/12],kappa=12),
    dict(times=[0,3,8],angles=[0,.5000000000002,0],window=[-.4,.4],kappa=1e12),
]:
    try:
        r=fit(case)
        print(r['status'],r['best_speeds'],r['gap_log_likelihood'])
        x=r['peaks']
        print(x[0]['relative_log_likelihood']-x[1]['relative_log_likelihood'])
    except ValueError as e:
        print(type(e).__name__,str(e))
PY
```

第一例返回 `ValueError max() iterable argument is empty`。此处原始剖面模为 |1+2cos(8πv)|，靠近 1/12 的左侧随 v 增加而递减，包含的左端就是最大值。固定的导数容差把真实边界候选删掉了。第二例返回 `tied_peaks`、零差值，同时列出的两个峰对数似然相差 1.2451171875。用十进制精确输入、60 位工作精度单独求两个极大点约为 −0.1224538485231468892 和 +0.1224538485231388061，对数似然相差 1.2454902737，优势约 3.47 倍。两峰并非由别名周期产生。README 已提示极高 κ 时关注容差，但同时输出互相冲突的峰差和同分证据会直接改变拒判结果。

```sh
python -B - <<'PY'
import mpmath as m
m.mp.dps=60
t=[0,3,8]
y=[0,m.mpf('0.5000000000002'),0]
def score(v):
    return abs(sum(m.exp(2j*m.pi*(a-v*b)) for a,b in zip(y,t)))
roots=[m.findroot(lambda v:m.diff(score,v),(v-.001,v+.001)) for v in [-.122,.122]]
print(m.nstr((score(roots[0])-score(roots[1]))*10**12,15))
PY
```

**修正及复验条件。** 用导数根及单调段的方向可靠识别半开窗端点，窄窗样例应返回左端峰，取其右侧镜像时应标注不可达上界。判断别名可利用精确周期，数值无法分辨的其他峰应给出相应状态；独立峰在第二例中应选负速度，并报告约 1.2455 的正似然差。补验原 4/2/1 等价类、时间原点不变性及模拟数据的主比较。
