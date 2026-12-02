# P03 冻结 V1 独立复现与反例审查

签名 `/root/review_repro` · 被审提交 `dd17269ebcb8c5a1a83532358913e0339c4cbaf5` · 2026-12-01 UTC

抽取范围仅含 `crossing-curve--6e0609a3--p03`。评审使用隔离目录、CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0。以下命令从仓库目录执行，使用新输出路径。

```sh
repo=$PWD
work=$(mktemp -d)
git -C "$repo" archive dd17269ebcb8c5a1a83532358913e0339c4cbaf5 crossing-curve--6e0609a3--p03 | tar -x -C "$work"
cd "$work/crossing-curve--6e0609a3--p03"
python -B -m unittest -v
python -B crossing.py run --out repro.json
python -B crossing.py analyze repro.json --out repro-summary.json
python -B crossing.py exact --side 4 --out repro-exact.json
python -B crossing.py run --seed 94231 --out other.json
python -B crossing.py analyze other.json --out other-summary.json
cmp repro.json evidence/raw.json
cmp repro-summary.json evidence/summary.json
cmp repro-exact.json evidence/exact-4.json
sha256sum repro*.json
```

## 独立判断与边界

9 个测试通过，原始计数、分析结果和 4×4 枚举的 JSON 分别逐字节匹配。64 批每臂 7,168 个格子的原始 SHA-256 为 `b0fe3739bf850b062150ecfcdcf5848d0d61160cb9a3b9641b420332f397e28d`。独立用 SciPy 的二项生存函数和 NumPy 的样本协方差从直方图计算，中间两点的差值 0.4775090984，SE 0.0027880604，方差和比 0.0916247367，差值方差比 0.2386853835。新种子 94231 的数值依次为 0.4810826790、0.0030429352、0.0699203584、0.3083988267。

独立采用位移泛洪算法枚举 65,536 个掩码，17 个占据数组的计数逐项匹配，第 6 个占据数有 390 个贯通构型。默认尺寸和预算的两项描述性判据获支持，机器耗时没有随原始模拟作逐字节比较。

1×1 格子的首次贯通必为第 1 步，任意批次估计都应相等，增量协方差矩阵应为零。以下合法运行却给 `trace_ratio=8.073976076935016e-33`、`central_ratio=1.0`、`central_decision=missed`、增量 SE 约 3.20×10⁻¹⁷，正确中央比值为 null、判定为 undefined。对相等的行用求和后除以 13 来居中使舍入误差得到正方差。修复这一错误判定后再确认该边界。

```sh
python -B crossing.py run --side 1 --batches 13 --budget 7 --seed 42 --out s1.json
python -B crossing.py analyze s1.json
```

## 独立计算命令

在同一项目目录运行以下命令，可独立核对上述原始数据读数和新种子结果。

```sh
python - <<'PY'
import json, numpy as np
from scipy.stats import binom
for root in ['repro','other']:
 raw=json.load(open(root+'.json')); h=np.array([r['threshold_histogram'] for r in raw['batches']]); w=np.array([r['bfs_crossings'] for r in raw['batches']])
 b=raw['config']['budget']; p=np.array(raw['probabilities']); k=np.arange(h.shape[1])
 a=h@binom.sf(k[:,None]-1,h.shape[1]-1,p)/b; c=np.cov(a.T)
 d=a[:,4]-a[:,2]; print(root, 'ratio1',np.trace(c)/np.var(w/(b//7),axis=0,ddof=1).sum(),'ratio2',np.var(d,ddof=1)/(c[2,2]+c[4,4]),'delta',np.mean(d),'se',np.std(d,ddof=1)/len(d)**.5)
def crosses(mask):
 v=mask&0x000f
 while True:
  new=v|((v<<4|v>>4|(v&0x7777)<<1|(v&0xeeee)>>1)&mask)
  if new==v: return bool(new&0xf000)
  v=new
counts=[0]*17
for m in range(1<<16): counts[m.bit_count()]+=crosses(m)
print('independent counts',counts)
assert counts==json.load(open('repro-exact.json'))['counts']
PY
```
