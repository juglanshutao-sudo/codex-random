# 分母封顶的单位分数 · 独立复现终审

冻结提交 `e06f469f66b64b6fc86747a565d83182c7b6b6f4`，2026-12-03，CPython 3.12.14、Linux x86_64。直接从 Git 树提取文件到临时目录；以下命令以项目根目录为工作目录。

**判定：通过。** 5/12 的贪心反例和 D=23 到 24 的成功数差回落均可复现。独立审查覆盖全部声明支持的 27,924 组输入及 V2 每个整数边界。关于任意项数的证明仅适用于指定分母集中的 18/23。

* **原问题。** 重跑 V1 的独立组合枚举，检查 179 个目标、39 个上限、4 个项数限制。数值、合法见证和贪心轨迹均吻合。
* **V2。** 另用按候选分母更新的分层子集和动态规划求最短长度，逐次重建 141 个按分数分类的事件，核对 38 个相邻上限的全部事件计数。六个差距回落均能由逐题变化解释。23→24 时 5 题贪心获救、1 题两法同时新解；13/24 同时出现获救和最短项数缩短，两个标签允许重叠。
* **V3。** 11/20 的最短可行解在 D=10 首次出现（3 项），到 D=20 首次缩短为 2 项；这也是以「最小可行 D」替代「最短项数」会选错目标的实例。对于 18/23，将各项乘以 2…40 的最小公倍数后，单个非零模 23 贡献只能来自分母 23，余数为 19。目标余数 20 既不等于 0 也不等于 19，故任意项数均无法表示。其他目标仍应按其各自的项数限制解读。

```sh
set -o pipefail
python3 -B -m unittest -q
out=$(mktemp -d)
python3 -B boundaries.py --out "$out" | cmp - evidence/v2-boundaries.txt
cmp "$out/integer-events.csv" evidence/integer-events.csv
cmp "$out/integer-transitions.csv" evidence/integer-transitions.csv
python3 -B audit.py | cmp - evidence/v3-audit.txt
```

6 个测试通过，上述四个 cmp 返回 0。

## 终审独立计算

原始输出如下。

```text
events 141 transitions 38 11/20 changes [(2, None, False), (10, 3, False), (20, 2, True)]
residues 0 19 target 20
```

重跑命令如下。

```sh
python3 -B - <<'PY'
from collections import Counter
from fractions import Fraction as F
from math import lcm
from csv import DictReader
L=lcm(*range(2,41)); targets={F(a,b) for b in range(2,25) for a in range(1,b)}
sums=[{0},set(),set(),set(),set()]; last={}; events=Counter(); fronts=[]
for d in range(2,41):
    for k in range(4,0,-1):
        sums[k].update(z+L//d for z in sums[k-1] if z+L//d<L)
    for q in targets:
        length=next((k for k in range(1,5) if q*L in sums[k]),None)
        rem=q; used=0
        while rem and used<4:
            i=-(-rem.denominator//rem.numerator)
            if i>d:break
            used+=1; rem-=F(1,i)
        greedy=not rem
        if q in last:
            old,g=last[q]
            if old is None and length: events[d,str(q),'new_both' if greedy else 'new_exact_only']+=1
            if old and not g and greedy:events[d,str(q),'rescued']+=1
            if old and length<old:events[d,str(q),'shorter']+=1
        if q==F(11,20) and last.get(q)!=(length,greedy):fronts.append((d,length,greedy))
        last[q]=length,greedy
stored=Counter((int(r['to_D']),r['q'],r['event']) for r in DictReader(open('evidence/integer-events.csv')))
assert events==stored
for t in DictReader(open('evidence/integer-transitions.csv')):
    d=int(t['to_D'])
    for kind in ('new_both','new_exact_only','rescued','shorter'):
        assert int(t[kind])==sum(v for (cap,q,tag),v in events.items() if cap==d and tag==kind)
assert {d for d in range(2,41) if (L//d)%23}=={23}
print('events',sum(events.values()),'transitions',38,'11/20 changes',fronts)
print('residues',0,(L//23)%23,'target',(18*(L//23))%23)
PY
```
