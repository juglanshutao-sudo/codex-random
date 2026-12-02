# P01 冻结 V1 独立复现与反例审查

签名 `/root/review_repro` · 被审提交 `51a850e7e1a0a906618bdd695485a61ea0de480d` · 2026-12-01 UTC

抽取范围仅含 `gap-atlas--6e0609a3--p01`。评审使用隔离目录、CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0。以下命令从仓库目录执行，使用新输出路径。

```sh
repo=$PWD
work=$(mktemp -d)
git -C "$repo" archive 51a850e7e1a0a906618bdd695485a61ea0de480d gap-atlas--6e0609a3--p01 | tar -x -C "$work"
cd "$work/gap-atlas--6e0609a3--p01"
python -m unittest discover -s tests -v
python gap_atlas.py bench --out reproduction
python gap_atlas.py bench --seed 94231 --out checkseed
python gap_atlas.py fill examples/input.csv filled.csv
cmp filled.csv examples/filled.csv
diff -qr reproduction evidence/default
sha256sum reproduction/*
```

## 独立判断与边界

5 个测试通过。默认 2,048 个唯一条件/重复编号均出现且每对掩码删点数相等。默认逐次 CSV 的 SHA-256 为 `694d6752c765701902182911f4f9cea76dca7bac755a1730f1c2583851387144`，两个结果文件及示例填充输出分别与发布产物逐字节相同。

从两列 RMSE 重算每个增益。无噪声振荡 IID 的 128 次中位增益为 0.7343260142，原方案的 2,000 次百分位区间为 [0.7154038549, 0.7476328417]。独立随机流重抽 10,000 次得到 [0.71714685, 0.74763421]。连续缺失对应 0.5503160194，带噪 IID 为 −0.2217297298。无噪声折线的有效比值数为 65 和 31，说明默认结果没有将零分母当作零增益。用新种子 94231，前三个中位数依次为 0.7410200964、0.5740805037、−0.2193350928；非预设运行的判定为 null。

隐藏脉冲反例取五个等距点，只有中心值为 1。遮住中心后，两种预测均为 0。主判据在声明范围得到支持。对用户 CSV 的一般性结论需要改进：下例三个合法严格递增的 Unix 纳秒时间被转换成同一浮点数，命令返回 2，并报告“timestamps must be strictly increasing”。中心恰为两个锚点的中点，理论上应填 1。应修复或明确并检测时间的精度要求。

```sh
cat > ns.csv <<'EOF'
time,value
1700000000000000000,0
1700000000000000001,
1700000000000000002,2
EOF
python gap_atlas.py fill ns.csv ns-filled.csv
```

## 独立计算命令

在同一项目目录运行以下命令，可独立核对上述原始数据读数和新种子结果。

```sh
python - <<'PY'
import csv, pathlib, math
from collections import defaultdict
from statistics import median
import numpy as np
from gap_atlas import fit
for root in ['reproduction','checkseed']:
 rows=list(csv.DictReader(open(pathlib.Path(root)/'trials.csv')))
 assert len(rows)==2048 and len({(r['trial'],r['family'],r['noise'],r['pattern']) for r in rows})==2048
 for a,b in zip(rows[::2],rows[1::2]):
  assert (a['trial'],a['family'],a['noise'],a['held_out'])==(b['trial'],b['family'],b['noise'],b['held_out'])
 groups=defaultdict(list)
 for r in rows:
  if r['gain']:
   gain=1-float(r['pchip_rmse'])/float(r['linear_rmse']); assert gain==float(r['gain'])
   groups[r['family'],r['noise'],r['pattern']].append(gain)
 print(root,[(key,len(groups[key]),median(groups[key])) for key in [('oscillation','0.0','iid'),('oscillation','0.0','burst'),('oscillation','0.025','iid'),('kink','0.0','iid'),('kink','0.0','burst')]])
 x=np.array(groups['oscillation','0.0','iid'])
 b=np.random.default_rng(8132).choice(x,(10000,len(x)))
 print('independent median CI',np.quantile(np.median(b,axis=1),[.025,.975]))
t=np.array([0,.25,.5,.75,1]); y=np.array([0,0,1,0,0]); obs=t!=.5
print('pulse truth/linear/pchip',y[~obs],*fit(t[obs],y[obs],t[~obs]))
PY
```
