# 分母封顶的单位分数 · 独立复现评审 V1

检查版本 `20a75a79ecaf9e17b2ddfac7c7a0bdd34035f4d7`。2026-12-03 在 x86_64、Python 3.12.14 标准库环境中执行。按 Git 树对象校验文件内容后，使用临时副本运行。以下命令的起始目录为本项目目录。

## 判定

5/12 在 D=6、K=2 时的唯一两项解为 1/4+1/6。贪心先取 1/3，只余超限的 1/12。四个登记上限的全表与翻转表均可重现。进一步逐个扫描 D=2…40 表明，两法成功数之差会局部缩小。最短项数随候选集扩大而不增的结论通过全域检查。

## 从终端复现

```sh
python3 -B -m unittest -q
tmpdir=$(mktemp -d)
python3 -B lab.py scan --caps 6 12 24 40 --terms 4 --max-b 24 --out "$tmpdir"
cmp "$tmpdir/pairs.csv" evidence/pairs.csv
cmp "$tmpdir/flips.csv" evidence/flips.csv
python3 -B lab.py solve 5/12 --cap 6 --terms 1
python3 -B lab.py solve 5/12 --cap 6 --terms 2
python3 -B lab.py solve 5/12 --cap 12 --terms 2
```

4 个测试通过，716 个配对结果、120 个翻转记录逐字节一致。

| D | 样本 | 精确成功 | 贪心成功 | 首个反例（按分母、分子） |
|---:|---:|---:|---:|---|
| 6 | 179 | 16 | 9 | 5/12 |
| 12 | 179 | 50 | 29 | 4/5 |
| 24 | 179 | 99 | 61 | 2/7 |
| 40 | 179 | 117 | 74 | 3/7 |

固定 D=6，将 K 从 1 增至 2，精确法从无解变为两项可解。再将 D 改为 12，两法均返回 (3,12)。小例逐层和可直接手算。

## 独立复算与反例

以最大分母 d 组织 itertools.combinations，穷举所有不超过四元素的互异分母子集。把倒数缩放为整数后查确切和，独立记录每个目标的最短长度。贪心对从小到大的分母逐个试取。对全部 39 个支持的 D、4 个 K、179 个真分数，逐一比较精确法的最短长度、分母合法性、分数和、贪心选取轨迹和可行性。

```text
D 6 exact-only 7 previous 4
D 12 exact-only 21 previous 23
D 20 exact-only 32 previous 34
D 24 exact-only 38 previous 43
D 28 exact-only 38 previous 39
D 30 exact-only 35 previous 38
D 36 exact-only 39 previous 41
D 40 exact-only 43 previous 43
paired cases 27924
```

previous 列指前一整数 D 的差值。例如固定 K=4，从 D=23 放宽到 24，精确法独有的成功数从 43 降到 38。该结果给出将四点差距增长外推到每个整数的具体反例，未发现与项目所陈述的有限样本结论冲突。

## 可重跑的独立检查

在项目目录执行以下命令。

```sh
python3 -B - <<'PY'
from fractions import Fraction as F
from itertools import combinations
from math import lcm
from lab import solve
targets=sorted({F(a,b) for b in range(2,25) for a in range(1,b)},key=lambda f:(f.denominator,f.numerator))
s=lcm(*range(2,41)); values={int(q*s):q for q in targets}
best={}; cases=0; previous_gap=0
for d in range(2,41):
    for k in range(1,min(4,d-1)+1):
        for ds in combinations(range(2,d),k-1):
            v=sum(s//i for i in ds)+s//d
            if v in values:
                q=values[v]; best[q]=min(k,best.get(q,k))
    gap=0
    for q in targets:
        for k in range(1,5):
            out=solve(q,d,k); ds=out['exact']['ds']
            length=best.get(q,5)
            assert len(ds)==(length if length<=k else 0)
            if ds:assert sum(F(1,i) for i in ds)==q and ds==sorted(set(ds)) and min(ds)>=2 and max(ds)<=d
            remaining=q
            chosen=[]
            for i in range(2,d+1):
                if len(chosen)<k and F(1,i)<=remaining:
                    remaining-=F(1,i); chosen.append(i)
            assert chosen==out['greedy']['ds']
            assert (not remaining)==(out['greedy']['status']=='found')
            if k==4:gap+=bool(ds and remaining)
            cases+=1
    if d in (6,12,24,40) or gap<previous_gap:
        print('D',d,'exact-only',gap,'previous',previous_gap)
    previous_gap=gap
print('paired cases',cases)
PY
```
