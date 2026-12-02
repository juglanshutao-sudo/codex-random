# P01 最终独立复验

签名 `/root/review_repro` · 最终被审提交 `9d62cb26ab8435147324ce91bf822187bc4dbd65` · 2026-12-01 UTC

**结论：通过上述提交所声明用途和模拟范围的复验。** V1 反例已由公开入口验证，V3 独立计算及复跑结果如下。

10 项测试通过。原默认 2,048 行数据与摘要、V3 的 5,760 行追试与摘要均完整重建并与归档逐字节相同。追试 CSV 的 SHA-256 为 `83ed9d33735591539cc40ad316cbf3fed324d0b0ec549e5a4202d038d121e465`。V1 反例的三个 Unix 纳秒时间戳按原样保留，中心输出 `1.0,1.0,filled`。

用每行 RMSE 独立重算增益。IID 初次由正变负发生在 0.003–0.004，两个网格点的中位数为 +0.09039033 和 −0.04197817。连续缺测发生在 0.0100–0.0125，分别为 +0.07819336 和 −0.00082724。用新种子 591397 对整条误差轨迹重抽 3,000 次，两个机制均为 3,000/3,000 次检出，包络分别为 [0.003,0.004] 和 [0.010,0.020]。这是已测振荡模型上的离散网格结论。此前报告的无观测脉冲不可识别限制仍适用。

## 冻结版本提取和运行

在仓库根目录执行。此次环境为 CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0。

```sh
repo=$PWD
work=$(mktemp -d)
git -C "$repo" archive 9d62cb26ab8435147324ce91bf822187bc4dbd65 gap-atlas--6e0609a3--p01 | tar -x -C "$work"
cd "$work/gap-atlas--6e0609a3--p01"
export OPENBLAS_NUM_THREADS=1
python -m unittest discover -s tests -v
python gap_atlas.py bench --out reproduction
python gap_atlas.py noise-sweep --out sweep
diff -qr sweep evidence/noise-sweep
diff -qr reproduction evidence/default
cat > ns.csv <<'EOF'
time,value
1700000000000000000,0
1700000000000000001,
1700000000000000002,2
EOF
python gap_atlas.py fill ns.csv ns-filled.csv
cat ns-filled.csv
sha256sum sweep/*
```

## 独立算法与实测输出

```sh
python - <<'PY'
import csv, json
import numpy as np
from pathlib import Path
rows=list(csv.DictReader(open('evidence/noise-sweep/trials.csv')))
s=json.load(open('evidence/noise-sweep/summary.json'))
levels=np.array(s['levels']); x=np.full((192,len(levels),2),np.nan)
for r in rows:
 t=int(r['trial']); k=list(levels).index(float(r['noise'])); j=['iid','burst'].index(r['pattern'])
 assert np.isnan(x[t,k,j]); x[t,k,j]=1-float(r['pchip_rmse'])/float(r['linear_rmse'])
assert np.all(np.isfinite(x))
m=np.median(x,axis=0); observed=[]
rng=np.random.default_rng(591397)
for j in range(2):
 d=np.flatnonzero((m[:-1,j]>0)&(m[1:,j]<=0))
 print('observed',j,levels[d],levels[d+1],m[d,j],m[d+1,j])
first=[[],[]]
for i in range(3000):
 c=np.median(x[rng.integers(0,len(x),len(x))],axis=0)
 for j in range(2):
  w=np.flatnonzero((c[:-1,j]>0)&(c[1:,j]<=0))
  if len(w): first[j].append(w[0])
for j,v in enumerate(first):
 idx=np.array(v)
 print('envelope',j,len(idx),np.quantile(levels[idx],.025),np.quantile(levels[idx+1],.975))
PY
```

```text
observed 0 [0.003] [0.004] [0.09039033] [-0.04197817]
observed 1 [0.01] [0.0125] [0.07819336] [-0.00082724]
envelope 0 3000 0.003 0.004
envelope 1 3000 0.01 0.02
```
