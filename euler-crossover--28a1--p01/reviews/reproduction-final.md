# Euler 加速分界 · 独立复现终审

冻结提交 `e06f469f66b64b6fc86747a565d83182c7b6b6f4`，2026-12-03，CPython 3.12.14、Linux x86_64。直接从 Git 树提取文件到临时目录；以下命令以项目根目录为工作目录。

**判定：通过。** 几何族在 q=1/3 的截断误差等号点、对数族 q=1/3 的第 49 项浮点排序偏离，以及 V2 的容差纠错均可复现。V3 的有限预算分界与第三种算法的数值对照也通过独立核对。

| 复核项 | 实测 |
|---|---|
| 原问题 | 重跑 V1 独立脚本，448 项逐项和、截断赢家、浮点赢家与舍入误差吻合；60 行固定网格逐字节复现 |
| V2 临界容差 | 原 83 位 Decimal 阈值现返回未达。另取 q=2/5、N=1，按正负交错的第 240、241 个部分和构造阈值，两侧返回未达、达标 |
| V3 交叉界 | 五个偶数预算下，分别直接比较两种有理近似，10 个已发表端点均给出所需相反符号 |
| V3 交叉与 CRVZ | 用 190 位十进制对数重算 28 个截断比，全部落入报告区间。用闭式阶乘系数计算第三种方法，28 个截断误差及其上界吻合 |

q=11/20 的对数族首次由 Euler 胜出在 N=10。另取 q=3/5，首次胜出提前到 N=5。这是将「十项才换向」推广到其他 q 的反例。独立审查覆盖给出的五个分界包围和二十八组 CRVZ 预算，未测试第三种算法的浮点稳定性。

```sh
set -o pipefail
python3 -B -m unittest -q
python3 -B experiment.py | cmp - evidence/v1.csv
python3 -B threshold_probe.py | cmp - evidence/v2-cutoffs.txt
python3 -B budget_study.py | cmp - evidence/v3-log-budgets.csv
python3 -B budget_study.py --boundaries | cmp - evidence/v3-boundaries.csv
```

实测 12 个测试通过，上述四个 cmp 全部返回 0。

## 终审独立计算

原始输出如下。

```text
q 11/20 first Euler truncation win 10
q 3/5 first Euler truncation win 5
cutoffs 2/2, endpoint signs 10/10, ratios and CRVZ coefficients 28
```

重跑命令如下。

```sh
python3 -B - <<'PY'
import csv
from decimal import Decimal as D, getcontext
from fractions import Fraction as F
from math import factorial
from crossover import analyse
getcontext().prec=190
def dec(f): return D(f.numerator)/D(f.denominator)
def sums(q,n):
    a=sum((-q)**j/(j+1) for j in range(n))
    e=sum((1-(1-q)**k)/(k*q*2**k) for k in range(1,n+1))
    return a,e
def reference(q): return (1+dec(q)).ln()/dec(q)
q=F(2,5)
lo=sum((-q)**j/(j+1) for j in range(240)); hi=lo+q**240/241
assert [analyse(q,'log',1,t-F(1,2))['first_within_tolerance']['euler'] for t in (lo,hi)]==[None,1]
for row in csv.DictReader(open('evidence/v3-boundaries.csv')):
    n=int(row['N']); l,h=map(F,[row['q_lower'],row['q_upper']])
    a,e=sums(l,n); assert a>e
    a,e=sums(h,n); assert e>a
count=0
for row in csv.DictReader(open('evidence/v3-log-budgets.csv')):
    q=F(row['q']); n=int(row['N']); a,e=sums(q,n); truth=reference(q)
    ratio=abs((dec(e)-truth)/(dec(a)-truth))
    assert D(row['ratio_lower'])<=ratio<=D(row['ratio_upper'])
    c=[4**i*n*factorial(n+i-1)//(factorial(n-i)*factorial(2*i)) for i in range(n+1)]
    d=sum(c)
    crvz=sum(F((-1)**j*sum(c[j+1:]),d)*q**j/(j+1) for j in range(n))
    assert F(row['CRVZ_relative_bound'])==F(1,d)
    diff=dec(crvz)-truth; assert abs(diff)<truth/D(d)
    assert abs(diff-D(row['CRVZ_trunc']))<=abs(diff)*D('5e-9')
    count+=1
for q in [F(11,20),F(3,5)]:
    s=reference(q)
    first=next(n for n in range(1,50) if (lambda a,e: abs(dec(e)-s)<abs(dec(a)-s))(*sums(q,n)))
    print('q',q,'first Euler truncation win',first)
print('cutoffs 2/2, endpoint signs 10/10, ratios and CRVZ coefficients',count)
PY
```
