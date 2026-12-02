# P04 最终独立复验

签名 `/root/review_repro` · 最终被审提交 `96bf4506440aef4d4d4c1ea7622da53f4339496f` · 2026-12-01 UTC

**结论：通过上述提交所声明用途和模拟范围的复验。** V1 反例已由公开入口验证，V3 独立计算及复跑结果如下。

13 项测试通过，归档的 86,400 个区间和 24 个对照以及其他默认产物逐字节重建。V3 校准表的 SHA-256 为 `61875904fc2c9ece2498b7ea7cf20090edb0c4e96f3fea406d0bd60039583222`。CLI 处理交替 ±1e200 后得到有限的 SE 5e199。四个相等的 1e308 给出相同的均值和区间端点、SE 为零。交替 ±1e−200 保留非零 SE 5e−201。

独立构造稠密协方差矩阵 Cᵢⱼ=ρ^|i−j| 和每个块的权重矩阵 A，从 ACAᵀ 计算全部候选块的协方差与池中心方差，又从原始端点表读出 132×600 个条件标准误独立算出均方根比。理论及实测列的最大误差均为 1.34×10⁻¹⁵。在 n=128、ρ=.7 下，IID、固定块 8、移动块 8 的理论比依次为 0.41536205、0.79307838、0.79127053，模拟比分别为 0.41428785、0.78785135、0.78412583。校准验证了误差尺度，覆盖率的研究判据仍来自原配对模拟。

## 冻结版本提取和运行

在仓库根目录执行。此次环境为 CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0。

```sh
repo=$PWD
work=$(mktemp -d)
git -C "$repo" archive 96bf4506440aef4d4d4c1ea7622da53f4339496f block-season--6e0609a3--p04 | tar -x -C "$work"
cd "$work/block-season--6e0609a3--p04"
export OPENBLAS_NUM_THREADS=1
python -m unittest discover -s tests -v
python experiment.py --out reproduction
python audit.py reproduction
diff -qr evidence/default reproduction
python calibrate.py reproduction/trials.csv.gz > cal.csv
cmp cal.csv evidence/calibration.csv
cat > big.csv <<'EOF'
x
1e200
-1e200
1e200
-1e200
EOF
python block_season.py big.csv --method iid --length 1 --draws 1000 --seed 1
sha256sum cal.csv
```

## 独立算法与实测输出

```sh
python - <<'PY'
import csv, gzip
import numpy as np
from collections import defaultdict
from block_season import bootstrap
raw=defaultdict(list)
with gzip.open('evidence/default/trials.csv.gz','rt') as f:
 for r in csv.DictReader(f):
  if r['method']!='oracle': raw[int(r['n']),float(r['rho']),int(r['length']),r['method']].append(float(r['conditional_se']))
max_e=max_m=0
for r in csv.DictReader(open('evidence/calibration.csv')):
 n,rho,L,m=int(r['n']),float(r['rho']),int(r['length']),r['method']
 i=np.arange(n); C=rho**abs(i[:,None]-i)
 starts=range(0,n-L+1,1 if m=='moving' else L)
 A=np.array([(np.logical_and(i>=k,i<k+L)/L) for k in starts]); cov=A@C@A.T
 true=C.mean()**.5; expected=((np.diag(cov).mean()-cov.mean())/(n//L))**.5/true
 with np.errstate(all='raise'): measured=np.sqrt(np.mean(np.square(raw[n,rho,L,m])))/true
 max_e=max(max_e,abs(expected-float(r['expected_rms_ratio'])))
 max_m=max(max_m,abs(measured-float(r['measured_rms_ratio'])))
 if n==128 and rho==.7 and (m=='iid' or L==8): print(n,rho,L,m,expected,measured)
assert len(raw)==132 and all(len(x)==600 for x in raw.values()) and max(max_e,max_m)<1e-12
print('maximum absolute differences',max_e,max_m)
for x in ([1e308]*4,[1e200,-1e200]*2,[1e-200,-1e-200]*2):
 a=bootstrap(x,1,'iid',1000,np.random.default_rng(1))
 print('edge',x[0],a.mean,a.lower,a.upper,a.bootstrap_se)
PY
```

```text
128 0.7 1 iid 0.41536205171061596 0.4142878548270003
128 0.7 8 fixed 0.79307837946034 0.7878513547208147
128 0.7 8 moving 0.7912705259319266 0.7841258343089385
maximum absolute differences 1.3322676295501878e-15 1.3322676295501878e-15
edge 1e+308 1e+308 1e+308 1e+308 0.0
edge 1e+200 0.0 -1e+200 1e+200 5e+199
edge 1e-200 0.0 -1e-200 1e-200 5e-201
```
