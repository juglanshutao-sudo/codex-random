# P04 冻结 V1 独立复现与反例审查

签名 `/root/review_repro` · 被审提交 `522b56f55c4fc267b8c75e5ce89da8688bcbc607` · 2026-12-01 UTC

抽取范围仅含 `block-season--6e0609a3--p04`。评审使用隔离目录、CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0。以下命令从仓库目录执行，使用新输出路径。

```sh
repo=$PWD
work=$(mktemp -d)
git -C "$repo" archive 522b56f55c4fc267b8c75e5ce89da8688bcbc607 block-season--6e0609a3--p04 | tar -x -C "$work"
cd "$work/block-season--6e0609a3--p04"
python -m unittest discover -s tests -v
python experiment.py --out reproduction
python audit.py reproduction
diff -qr evidence/default reproduction
sha256sum reproduction/*
```

## 独立判断与边界

11 个测试通过；五个默认结果文件逐字节一致，逐条压缩记录的 SHA-256 为 `b7ca7c3c8ab322218c0f29f4eca494b1e2f9ff0ece90d99892c6f54160a12152`。审计输出 144 组、86,400 个区间、24 个配对差。独立从压缩逐条端点计算，主条件 ρ=.7、n=128 的移动块 8 覆盖 504/600，IID 覆盖 337/600。改善 167 条、恶化 0 条，净增 0.278333，配对 95% 区间 [0.242442, 0.314225]。在负相关 ρ=−.6，移动块反而比 IID 少覆盖 21/600 条，净差 −0.035 [−0.04972, −0.02028]。

再用独立向量化 AR(1) 生成器、卷积构造候选块及另一随机流 94231，运行每格 600 条、每条 499 次的两个条件。ρ=.7 的 IID、移动块覆盖为 365、521，改善 0.260 [0.22487, 0.29513]；ρ=−.6 时为 599、562，净差 −0.06167 [−0.08093, −0.04240]。结果支持固定主条件的预设门槛。

公开 CSV 工具的数值边界需要修复。下例四个值有限，精确条件 SE 为 5×10¹⁹⁹，CLI 因直接计算平方导致 SE 为 inf，在 JSON 序列化阶段抛 `ValueError: Out of range float values are not JSON compliant: inf`。四个相等的 1e308 也使均值溢出，正确区间应退化在 1e308。研究使用的单位方差高斯数据没有触发此问题。

```sh
cat > big.csv <<'EOF'
x
1e200
-1e200
1e200
-1e200
EOF
python block_season.py big.csv --method iid --length 1 --draws 1000 --seed 1
```

## 独立计算命令

在同一项目目录运行以下命令，可独立核对上述原始数据读数和新种子结果。

```sh
python - <<'PY'
import csv, gzip, numpy as np
from collections import defaultdict
from statistics import mean,stdev
from math import sqrt
from numpy.lib.stride_tricks import sliding_window_view
r=defaultdict(dict)
with gzip.open('evidence/default/trials.csv.gz','rt') as f:
 for row in csv.DictReader(f):
  if row['n']=='128':
   r[row['rho'],row['method'],row['length']][row['trial']]=int(float(row['lower'])<=0<=float(row['upper']))
for rho in ['-0.6','0.7','0.95']:
 a=r[rho,'moving','8']; b=r[rho,'iid','1']; d=[a[t]-b[t] for t in a]; se=stdev(d)/sqrt(len(d))
 print('file counts',rho,len(a),sum(a.values()),sum(b.values()),sum(x==1 for x in d),sum(x==-1 for x in d),mean(d),mean(d)-1.96*se,mean(d)+1.96*se)
rng=np.random.default_rng(94231)
for rho in [.7,-.6]:
 n=128; T=600; B=499; z=rng.normal(size=(T,n)); x=z.copy()
 for i in range(1,n): x[:,i]=rho*x[:,i-1]+sqrt(1-rho*rho)*z[:,i]
 hits=[]
 for row in x:
  a=[]
  for length in (1,8):
   candidates=np.convolve(row,np.ones(length)/length,'valid')
   y=rng.choice(candidates,(B,n//length)).mean(axis=1)
   low,high=row.mean()-np.quantile(y-candidates.mean(),[.975,.025])
   a.append(int(low<=0<=high))
  hits.append(a)
 h=np.array(hits); d=h[:,1]-h[:,0]; print('independent',rho,h.sum(axis=0),d.mean(),d.mean()-1.96*d.std(ddof=1)/sqrt(T),d.mean()+1.96*d.std(ddof=1)/sqrt(T))
PY
```
