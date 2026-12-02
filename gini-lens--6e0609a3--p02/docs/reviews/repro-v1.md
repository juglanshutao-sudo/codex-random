# P02 冻结 V1 独立复现与反例审查

签名 `/root/review_repro` · 被审提交 `65f307212a62cd7001360fa37ab069b55b0af9b4` · 2026-12-01 UTC

抽取范围仅含 `gini-lens--6e0609a3--p02`。评审使用隔离目录、CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0。以下命令从仓库目录执行，使用新输出路径。

```sh
repo=$PWD
work=$(mktemp -d)
git -C "$repo" archive 65f307212a62cd7001360fa37ab069b55b0af9b4 gini-lens--6e0609a3--p02 | tar -x -C "$work"
cd "$work/gini-lens--6e0609a3--p02"
python -m unittest -v test_core
python study.py run --repeats 12000 --seed 20261201 --out reproduction
python study.py run --repeats 12000 --seed 94231 --out checkseed
for f in reproduction/*; do cmp "$f" "evidence/canonical/${f#reproduction/}"; done
sha256sum reproduction/replicates.npz
```

## 独立判断与边界

5 个测试通过。18 × 12,000 = 216,000 条模拟在主运行中完整出现。五个重新生成的数值文件逐字节匹配，逐次 NPZ 的 SHA-256 为 `b0edb873c2797c39a18f25c5df052173e4c60d12b20bea02b464866b5d540f43`。

从逐次估计和解析总体真值重新计算：轻尾对数正态 n=8 的经验、缩放、刀切偏差分别为 −0.03844470、−0.00446160、−0.00122495，刀切减经验 MSE 为 +0.0006029302。重尾帕累托 n=32 的刀切偏差为 −0.10377692。新种子 94231 得到 −0.03817168、−0.00414958、−0.00090438 以及 +0.0007153634，重尾刀切偏差为 −0.10581101。独立种子三个判据方向一致。

Z85/n=8 的全零与单正值分别为 3,308、4,577，零约定使刀切偏差从共同支持集的 −0.09733044 转为全样本的 +0.03818926。报告准确说明了样本选择。另一个有效输入揭示独立数值缺陷：三个值均为正，CLI 刀切 1.3333333333333335；用精确十进制有理数计算，删去三项后的基尼值分别约为 0.5、0.5、1/6，刀切应为 1.2222222222222223。全行除以最大值使其余两个数同时下溢，影响删除最大值后的子样本。三个公布研究判断在所列模型中均可复核，但通用样本计算器需修复或明确拒绝该输入。

```sh
python study.py sample 1e-200 2e-200 1e200
```

## 独立计算命令

在同一项目目录运行以下命令，可独立核对上述原始数据读数和新种子结果。

```sh
python - <<'PY'
import numpy as np, math
from fractions import Fraction as F
from gini import estimate
for root in ['reproduction','checkseed']:
 with np.load(root+'/replicates.npz') as f:
  print(root,len(f.files),sum(len(f[k]) for k in f.files))
  for key, target in [('LN05_n8',math.erf(.25)),('P125_n32',2/3),('Z85_n8',.85+.15*math.erf(.35))]:
   x=f[key]; e=x[:,:3]-target; print(key,'bias',e.mean(0),'MSE delta J-G',np.mean(e[:,2]**2-e[:,0]**2))
   if key=='Z85_n8': print('support',np.bincount(x[:,3].astype(int),minlength=9)[:2], 'ordinary J bias',e[x[:,3]>=2,2].mean())
def raw(x):
 return sum(abs(i-j) for i in x for j in x)/(2*len(x)*sum(x))
x=list(map(F,('1e-200','2e-200','1e200')))
loo=[raw(x[:i]+x[i+1:]) for i in range(3)]
print('exact jack',float(3*raw(x)-2*sum(loo)/3),'estimated',estimate([[float(j) for j in x]])[0,2])
PY
```
