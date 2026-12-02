# P02 · 分层果园 · 最终冻结版复现与反例

评审人 `/root/audit_replication`，复验时间 2026-12-02 UTC，Linux/CPython 3.12.14。最终提交 `ce284f184e0ed857e20cc6e1b82ff90dd087c2f9`，V1 对照 `f9142397d50566ee7708dea6f087d35ad68181d0`。从 `/workspace/frozen68/final/P02/` 下的项目目录运行命令，输出写在临时目录。

**正式结论：通过。** 预设的加性、纯交互主面板及追加棋盘和临界点均可独立复现。12 项测试通过。初次运行绘图库时字体缓存提示当前目录只读，库自动使用临时目录，测试退出 0。以下缓存设置可在相同只读环境复验。主实验全部 20 份文件与 V1 冻结件逐字节一致，两次独立运行的结果与最终归档的两个目录也逐字节吻合。

```sh
MPLCONFIGDIR=/tmp/rvfin68_matplotlib XDG_CACHE_HOME=/tmp/rvfin68_cache python3 -B -m unittest discover -q
python3 -B study.py run /tmp/rvfin68_2a
python3 -B boundary.py /tmp/rvfin68_2b
diff -qr evidence/main /tmp/rvfin68_2a
diff -qr evidence/boundary /tmp/rvfin68_2b
```

两个目的目录需尚未创建。用 V1 报告的独立脚本从 18,432 个原始重复重算，主面板 n=16、加性时 d=2/8 的方差比仍为 0.004149/0.003992，n=4、纯交互时为 1.341421/1.279633。追加面板含 n=2/3/4 各 4,096 个重复。用每行同号象限数或 A/B 分量重建 6 个条件的方差比，最大绝对差低于 1e−12。

| 条件 | 原始行独立重算 | 精确总体比 |
|---|---:|---:|
| 棋盘 n=2 | 1.998064 | 2 |
| 棋盘 n=3 | 1.219895 | 11/9 |
| 棋盘 n=4 | 1.338859 | 4/3 |
| 混合 n=4，s=0.60 | 0.808650 | 0.80078125 |
| 混合 n=4，s=16/21 | 1.009651 | 1 |
| 混合 n=4，s=0.93 | 1.213910 | 1.20683594 |

另将棋盘一维分层的每一种层配对及跨界层的两个符号完整枚举，精确分数如表。混合临界点的 95% 区间 0.956582–1.068707 包含 1，两侧面板的区间分别完全低于、高于 1。结论针对独立均匀坐标、普通随机 LHS、指定符号边界或指定 A/B 函数。

## 独立复算脚本

将以下代码保存为 `/tmp/final-P02.py`，在项目目录执行 `python3 -B /tmp/final-P02.py`。原主实验已另用同目录 [V1 审查脚本与实测记录](repro-v1.md) 回算。

```python
import csv
from math import sqrt
from statistics import variance
from fractions import Fraction
from itertools import permutations,product
root='evidence/boundary/'
for rec in csv.DictReader(open(root+'summary.csv')):
    n=int(rec['n'])
    rows=list(csv.DictReader(open(root+f'raw-n{n}.csv')))
    assert [int(x['replicate']) for x in rows]==list(range(4096))
    assert all(int(x['lhs_calls'])==int(x['iid_calls'])==n for x in rows)
    def vals(m):
        if rec['model']=='checker':
            return [1+2*int(x[m+'_same_sign'])/n for x in rows]
        s=float(rec['share'])
        return [2+sqrt(1-s)*float(x[m+'_A'])+sqrt(s)*float(x[m+'_B']) for x in rows]
    observed=variance(vals('lhs'))/variance(vals('iid'))
    assert abs(observed-float(rec['ratio']))<1e-12
    print(rec['model'],n,rec['share'],round(observed,6))
for n in (2,3,4):
    # Axis 1 can be sorted by layer because the mean is symmetric in rows.
    middle=[-1,1] if n%2 else [1]
    def axis(v):
        return [-1]*(n//2)+([v] if n%2 else [])+[1]*(n//2)
    estimates=[Fraction(sum(a*b for a,b in zip(axis(v),ys)),n)
               for v,w in product(middle,repeat=2) for ys in permutations(axis(w))]
    ratio=n*sum(u*u for u in estimates)/len(estimates)
    print('exact',n,ratio)
```
