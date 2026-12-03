# 方法评审 · P04

独立评审人 `/root/method`。冻结提交 `20a75a79ecaf9e17b2ddfac7c7a0bdd34035f4d7`。复核环境为 Linux 6.18.64 x86_64、CPython 3.12.14 标准库。以下命令从对应项目目录运行。

**结论：分母封顶下的最短性、基线和成功率均通过复核。** 两法使用相同的 D、K 和分数集合，全部运算为整数或有理数。搜索以项数分层，按互异递增分母枚举；对任意首项后仍有正项，因此当前倒数必须严格小于余数，所余各项又均小于当前倒数。这支持实现的整数上下界与端点处理。本项目文件自 `07a4c83a` 起内容相同。

`python3 -B -m unittest -v` 通过 4 项。`python3 -B lab.py scan --caps 6 12 24 40 --terms 4 --max-b 24 --out /tmp/method-review-28a1/p04-out` 的精确/贪心成功数依次为 16/9、50/29、99/61、117/74。输出 pairs.csv 和 flips.csv 与冻结记录 SHA-256 相同，分别为 `72fb70c87a54ba1426ae8aeee42a57d6376580977d2f32f0bddda9a964779e7c` 和 `1a73bbc6f98951df36708ebb9e0b850327046f1c566691042642ceaf8d729460`。

**全域交叉检验。** 独立枚举 2…40 中所有不超过 4 项的组合，以有理和及最大分母建表，再逐一与实现的最短项数及同层首个见证比较。

```sh
python3 -B - <<'PY'
from fractions import Fraction as F
from itertools import combinations
from math import lcm
from lab import scan
caps=list(range(2,41)); L=lcm(*caps); best={}
summary,rows,_=scan(caps,4,24)
for k in range(1,5):
    for ds in combinations(caps,k):
        key=(sum(L//d for d in ds),ds[-1]); best.setdefault(key,(k,ds))
wrong=0
for row in rows:
    s=F(row['q'])*L
    candidates=[best[(s,d)] for d in range(2,row['D']+1) if (s,d) in best]
    want=min(candidates,default=(0,()))[1]
    wrong+=tuple(map(int,row['exact_ds'].split()))!=want
print(len(rows),wrong)
print([(r['D'],r['exact'],r['greedy'],r['gap']) for r in summary if r['D'] in (11,12)])
PY
```

实测 6981 个条件、0 个见证不符。D=11 时精确/贪心为 48/25，D=12 时为 50/29；仅精确方案成功的样本数从 23 降到 21。可在下一版展示这个具体反例，让读者区分“同一目标的最短项数随 D 单调”与“四个抽样点的成功率差逐渐增大”。当前说明已限定该趋势，不影响冻结结果。
