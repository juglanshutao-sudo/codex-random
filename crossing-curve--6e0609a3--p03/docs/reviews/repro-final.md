# P03 最终独立复验

签名 `/root/review_repro` · 最终被审提交 `de74f5b86e8c06cfaa73f5b63f0ad86267f64905` · 2026-12-01 UTC

**结论：通过上述提交所声明用途和模拟范围的复验。** V1 反例已由公开入口验证，V3 独立计算及复跑结果如下。

13 项测试通过。默认原始模拟、统计摘要与 V3 分解均逐字节重建。分解文件的 SHA-256 为 `ab07b6a8494826a21d433af863bfbd3d523a6691196b3fdc4332ac8695f2be0c`。1×1、13 批、每臂预算 7、种子 42 的 V1 反例现得迹比 0、中央增量方差比 null、判定 undefined。默认两个方差比为 0.09162473672228605、0.238685383471879。

将直方图展开成 7,168 个阈值，与 SciPy 二项生存函数逐观测相乘，用 NumPy 计算总体方差和条件噪声。四个七点方差和见下方原始输出，逐点与归档的最大绝对差为 4.06×10⁻¹⁵。每点“排列间方差 + 条件噪声 = 完整指示方差”误差最大 5.78×10⁻¹⁶。分解支持每点样本数相差七倍、随后以积分消去条件噪声的解释，适用于归档阈值经验分布。

## 冻结版本提取和运行

在仓库根目录执行。此次环境为 CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0。

```sh
repo=$PWD
work=$(mktemp -d)
git -C "$repo" archive de74f5b86e8c06cfaa73f5b63f0ad86267f64905 crossing-curve--6e0609a3--p03 | tar -x -C "$work"
cd "$work/crossing-curve--6e0609a3--p03"
export OPENBLAS_NUM_THREADS=1
python -B -m unittest -v
python -B crossing.py run --out repro.json
python -B crossing.py analyze repro.json --out repro-summary.json
cmp repro.json evidence/raw.json
cmp repro-summary.json evidence/summary.json
python -B crossing.py run --side 1 --batches 13 --budget 7 --seed 42 --out s1.json
python -B crossing.py analyze s1.json
python -B decompose.py repro.json > variance.json
cmp variance.json evidence/variance-budget.json
sha256sum variance.json
```

## 独立算法与实测输出

```sh
python - <<'PY'
import json
import numpy as np
from scipy.stats import binom
raw=json.load(open('evidence/raw.json'))
h=np.sum([r['threshold_histogram'] for r in raw['batches']],axis=0).astype(int)
threshold=np.repeat(np.arange(len(h)),h)
p=np.asarray(raw['probabilities']); budget=raw['config']['budget']
y=binom.sf(threshold[:,None]-1,len(h)-1,p)
mu=y.mean(axis=0); shared=mu*(1-mu)/budget
vals={'split_indicator':shared*len(p),'shared_indicator':shared,'conditioned':np.var(y,axis=0)/budget,'integrated_out':np.mean(y*(1-y),axis=0)/budget}
out=json.load(open('evidence/variance-budget.json'))
for name,data in vals.items():
 reported=np.array([r[name] for r in out['points']])
 assert np.max(np.abs(reported-data))<1e-14
 print(name,'sum',data.sum(),'max point error',np.max(np.abs(reported-data)))
print('per-point identity error',abs(vals['conditioned']+vals['integrated_out']-shared).max())
PY
```

```text
split_indicator sum 0.053710538238535034 max point error 4.05318140161981e-15
shared_indicator sum 0.007672934034076434 max point error 5.790723803245079e-16
conditioned sum 0.003686556619958546 max point error 2.8189256484623115e-17
integrated_out sum 0.003986377414118671 max point error 4.423544863740858e-17
per-point identity error 5.775544972830282e-16
```
