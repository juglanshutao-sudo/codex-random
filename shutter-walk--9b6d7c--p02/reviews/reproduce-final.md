# P02 独立复现与反例终验

三帧解析风险差的假平局已消除。七组补测的成对区间、排序以及精度下界均通过独立复核。

批次 20261202-9b6d7c。评审任务 `/root/review_reproduce`。从提交 `e761d4ac22549651ac87c1efd7030c8474753537` 的项目树 `8b42c210470b4d40379246308d098352a28c9769` 通过 git ls-tree 和 git cat-file 逐个导出到同一空临时根目录。Linux 6.18.64 x86_64，Python 3.12.14。独立数值验证环境另有 NumPy 2.3.5、SciPy 1.17.0、SymPy 1.14.0。

## 复验与独立观察

重跑 V1 原例 D=Δt=1、τ=0、σ=10⁸、三帧，summary.csv 中 mse_gap_exact 为 −4e16，精确整数 −40000000000000004 舍入至最近双精度数即该值。原先的 0 已消失。独立调用公开 CLI 检查种子 −2、−1、0、1、2、2⁶⁴、2⁶⁴+1，七条首轨的四项输出均互异。V1 报告中的另一条高斯采样路线仍观察到满曝光短轨与长轨的风险次序反转。

从新生成的 tracks.csv.gz 读回 7168 条记录，按轨配对重算七个 95% 区间，端点与导出值的绝对差均小于 10⁻¹²。以高斯二次型的迹从协方差矩阵重算两个估计的 MSE，七个风险差也在相同容差内一致。near-crossing 的解析差 −0.000589，样本区间 [+0.003036,+0.026321]，确认该次模拟反转方向。模拟的一个区间超出真实值符合文中个案解释。

精度校验直接计算密集高斯分布间的 KL 散度，改变 D 和 σ² 以中心差分近似曲率，再由信息矩阵求下界。该实现无需模态正弦展开。七组已标定下界及五个可定义的联合下界，与导出值误差均低于 4×10⁻⁶。65 帧且 σ=1 时得 0.3138902 和 0.3592280。12 项单测通过；七条件、六文件的新输出目录（含压缩原表）与快照逐字节相同；V2 回归 CSV 相同。

## 复跑命令

在冻结项目目录执行以下命令。

```sh
python -B -m unittest -q
python -B shutter_walk.py study --plan examples/full-exposure.csv --out ../full02
python -B shutter_walk.py study --plan examples/study.csv --out ../out02
python -B shutter_walk.py run --diffusion 1 --interval 1 --exposure 0 --sigma 1e8 --frames 3 --replicates 8 --seed 271 --out ../large02
python -B check_revisions.py > ../v2-ap02.csv
```

在项目的同级目录保存并运行下面的 `final02.py`。命令为 `OPENBLAS_NUM_THREADS=1 python -B final02.py`。V1 独立反例脚本和原始失败值另见 [初评](reproduce-v1.md)。

```python
from pathlib import Path
import csv, gzip, math
import numpy as np
base=Path(__file__).parent
raw={}
with gzip.open(base/'full02/tracks.csv.gz','rt') as f:
 for r in csv.DictReader(f): raw.setdefault(r['case'],[]).append((float(r['one']),float(r['cve'])))
precision={r['case']:r for r in csv.DictReader((base/'full02/precision.csv').open())}
for r in csv.DictReader((base/'full02/summary.csv').open()):
 name=r['case']; m=int(r['frames'])-1
 sig=float(r['sigma']); q=sig**2; P=precision[name]
 S=np.eye(m)*2-np.eye(m,k=1)-np.eye(m,k=-1); A=2*np.eye(m)-S/3
 C=A+q*S
 def kl(d,v):
  Q=d*A+v*S
  return (np.trace(np.linalg.solve(Q,C))-m+np.linalg.slogdet(Q)[1]-np.linalg.slogdet(C)[1])/2
 h=.0002
 ii=(kl(1+h,q)+kl(1-h,q)-2*kl(1,q))/h**2
 known=ii**-.5
 assert abs(known-float(P['cr_sd_known_sigma']))<4e-6
 joint=None
 if sig:
  jj=(kl(1,q+h)+kl(1,q-h)-2*kl(1,q))/h**2
  ij=(kl(1+h,q+h)-kl(1+h,q-h)-kl(1-h,q+h)+kl(1-h,q-h))/(4*h*h)
  joint=(ii-ij**2/jj)**-.5
  assert abs(joint-float(P['cr_sd_unknown_sigma']))<4e-6
 a,b=np.array(raw[name]).T
 gaps=(a-1)**2-(b-1)**2
 lo,hi=gaps.mean()+np.array([-1.,1.])*1.96*gaps.std(ddof=1)/len(gaps)**.5
 assert np.allclose([lo,hi],[float(r['lo95']),float(r['hi95'])],atol=1e-12,rtol=0)
 B=np.eye(m)/(2*m)
 E=(np.eye(m,k=1)+np.eye(m,k=-1))/(2*(m-1))
 def mse(W):
  return 2*np.trace(W@C@W@C)+(np.trace(W@C)-1)**2
 gap=mse(B)-mse(B+E)
 assert abs(gap-float(r['mse_gap_exact']))<1e-12
 print(name,round(known,7), None if joint is None else round(joint,7),round(lo,6),round(hi,6),round(gap,6))
print('all curves',sum(map(len,raw.values())))
```
