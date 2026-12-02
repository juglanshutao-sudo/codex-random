# P02 最终独立复验

签名 `/root/review_repro` · 最终被审提交 `66fb8178a282d93e1cb159d1af9ecf187a372d03` · 2026-12-01 UTC

**结论：通过上述提交所声明用途和模拟范围的复验。** V1 反例已由公开入口验证，V3 独立计算及复跑结果如下。

7 项测试通过。216,000 次的主运行、支持集表、配对比较、原始 NPZ 及运行摘要与归档逐字节相同。V3 示例 JSON 的 SHA-256 为 `5dc52bd3a7034f026d99936e92d24ea0d2db076daad3277d44f4dc2e5d230014`。V1 跨 400 个十进制数量级的输入得到刀切 1.2222222222222223，与精确有理数结果一致。

用 64 个独立随机整数样本，加 4 个涉及极大动态范围、重复、单正值、全零的样本，共检查 590 个删除位置。用显式成对差和 Fraction 有理数分别计算留一 Gini、与完整样本之差和刀切伪值。行号、收入和未定义返回值符合口径，最大数值绝对误差为 1.89×10⁻¹⁵。示例中删除 150 后 Gini 为 0.39285714285714285，伪值为 2.2757051865332114，全部伪值均值为 1.2124722411346611。普通 Gini 在剩余总收入为零时无定义。

## 冻结版本提取和运行

在仓库根目录执行。此次环境为 CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0。

```sh
repo=$PWD
work=$(mktemp -d)
git -C "$repo" archive 66fb8178a282d93e1cb159d1af9ecf187a372d03 gini-lens--6e0609a3--p02 | tar -x -C "$work"
cd "$work/gini-lens--6e0609a3--p02"
export OPENBLAS_NUM_THREADS=1
python -m unittest -v test_core
python study.py run --repeats 12000 --seed 20261201 --out reproduction
for f in reproduction/*; do cmp "$f" "evidence/canonical/${f#reproduction/}"; done
python study.py sample --influence 3 0 1 3 150 > influence.json
cmp influence.json evidence/influence.json
python study.py sample --influence 1e-200 2e-200 1e200
sha256sum influence.json
```

## 独立算法与实测输出

```sh
python - <<'PY'
import numpy as np, math
from fractions import Fraction as F
from gini import explain_deletions, estimate
def g(x):
 return sum(abs(a-b) for a in x for b in x)/(2*len(x)*sum(x)) if sum(x) else None
rng=np.random.default_rng(591397)
cases=[[F(str(a)) for a in r] for r in rng.integers(0,21,(64,9)).tolist()]
cases += [list(map(F,['1e-200','2e-200','1e200'])),list(map(F,[3,0,1,3,150])),list(map(F,[0,0,0,3])),list(map(F,[0,0]))]
maximum=0; checks=0
for xs in cases:
 x=list(map(float,xs)); rows=explain_deletions(x); n=len(x)
 for i,row in enumerate(rows):
  assert row['row']==i+1 and row['income']==x[i]
  without=g(xs[:i]+xs[i+1:]); checks+=1
  if without is None: assert row['gini_without'] is None and row['pseudovalue'] is None; continue
  for key,target in [('gini_without',without),('change',without-g(xs)),('pseudovalue',n*g(xs)-(n-1)*without)]:
   err=abs(row[key]-float(target)); maximum=max(maximum,err); assert err<5e-14
 if all(r['pseudovalue'] is not None for r in rows):
  assert math.isclose(sum(r['pseudovalue'] for r in rows)/n,estimate([x])[0,2],abs_tol=5e-14)
print('cases, deletions, maximum absolute error',len(cases),checks,maximum)
PY
```

```text
cases, deletions, maximum absolute error 68 590 1.887379141862766e-15
```
