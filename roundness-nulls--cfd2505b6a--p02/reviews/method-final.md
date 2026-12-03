# 最终方法评审 B · P02

任务 20261202-cfd2505b6a。项目 `roundness-nulls--cfd2505b6a--p02`，冻结 V3 `fbc8204f5f4b3362163563a11cbeca58f5eb1b76`。独立评审者 research_method，未参与实现。从指定 Git 树提取项目文件，在临时目录复验。Linux x86_64、Python 3.12.14；数值库版本为 NumPy 2.3.5、SciPy 1.17.0。

## 并列阶、鲁棒选角与配对误差通过

重跑完整实验，原始角网格、鲁棒角网格、768 行留出和 16 组汇总均与冻结 CSV 逐字节一致。独立用 QR 分解求平移投影的正交补，在 483 个候选各 25 种离散角差下重算 11 阶响应。与表中最弱增益的最大绝对差为 4.44×10⁻¹⁶。123 个名义候选有并列最弱阶，阶次集合全部一致。V1 缺项已补齐。

自制角差 (−1.37°, +0.81°) 和复系数，叠加二维同步移动，生成无噪声三通道。真实角反演的最大系数误差在名义方案、鲁棒方案上分别为 4.47×10⁻¹⁵、2.59×10⁻¹⁵ µm。仍用名义角时误差为 0.2133 和 0.2760 µm。这组输入中鲁棒布局误差更大，符合其仅优化离散网格最弱增益的目标。在 2°、0.06 µm 的 48 个留出种子中，鲁棒布局实际最弱增益较优 19 次，名义反演的共同频带 RMS 较优 30 次，校准反演较优 23 次。配对试验单位为种子。通过范围为所列离散角差与合成同步测量。

## 复验命令与自制输入

从该冻结版本的项目根目录执行。

```sh
OPENBLAS_NUM_THREADS=1 python run.py experiment --out /tmp/p02-method-replay
python verify_robust.py --out /tmp/p02-method-replay
python - <<'PY'
import numpy as np, csv
from itertools import product
from model import invert
ks=np.arange(2,13)
def gains(b,c):
 p=np.deg2rad([0,b,c]);axes=np.array([np.cos(p),np.sin(p)]).T
 q=np.linalg.qr(axes,mode="complete")[0][:,-1]
 return abs(np.exp(1j*np.outer(ks,p))@q)
tables=lambda file:list(csv.DictReader(open("evidence/"+file+".csv")))
maxerr=0;n=0
for r,s in zip(tables("angle-grid"),tables("robust-grid"),strict=True):
 b,c=int(s["B"]),int(s["C"]);g=gains(b,c)
 tied=ks[g<=g.min()+1e-12];assert list(tied)==list(map(int,r["weakest_orders"].split()))
 n+=len(tied)>1
 worst=min(gains(b+x,c+y).min() for x,y in product(range(-2,3),repeat=2))
 maxerr=max(maxerr,abs(worst-float(s["robust_min"])))
print("并列格点",n,"最坏增益最大误差",maxerr); assert maxerr<1e-12
t=2*np.pi*np.arange(256)/256
truth=(0.4+ks/20)*np.exp(1j*ks/7)
for b,c in [(60,200),(120,220)]:
 actual=[0,b-1.37,c+0.81];p=np.deg2rad(actual)
 raw=(np.exp(1j*(t[:,None,None]+p[None,:,None])*ks)@truth).real
 raw+=np.sin(5*t)[:,None]*np.cos(p)+np.cos(6*t)[:,None]*np.sin(p)
 hat,used=invert(actual,raw); other,used_nom=invert([0,b,c],raw)
 assert used.all() and used_nom.all() and np.max(abs(hat-truth))<1e-12
 print(b,c,gains(*actual[1:]).min(),np.max(abs(hat-truth)),np.max(abs(other-truth)))
PY
```
