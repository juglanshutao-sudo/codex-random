# P02 · 最终方法复验

批次 20261201-68f0cdf3。复验任务 /root/audit_method。最终冻结提交 `ce284f184e0ed857e20cc6e1b82ff90dd087c2f9`，原 V1 提交 `f9142397d50566ee7708dea6f087d35ad68181d0`。在最终冻结项目目录以 CPython 3.12.14 运行 `python -B -m unittest discover -v`，12 项通过。原独立审查脚本见 [V1 方法评审](method-v1.md)。

**M1 已关闭。** 从 README 的自定义参数重新生成 d=4、n=7 的三组估计，并由 plot.py 写出 SVG。解析 SVG 的 estimates-s0-d4、estimates-s0.5-d4、estimates-s1-d4 三个图元，各含实际数据标记；三幅面板的预算刻度均为 7，唯一维度图例为 d=4。原先空图和虚假维度图例均已消除。

**原实验。** 重新执行 V1 评审的独立脚本，18 个方差比、四个主要 95% 区间、18,432 条样本预算与 108 个重建设计均通过。

**深化。** 新实验重跑，在新目录得到的所有文件与 evidence/boundary 逐字节一致。独立从每个预算原始表的 4,096 个配对及样本数重算六个方差比。棋盘 n=2、3、4 依次为 1.998064、1.219895、1.338859；独立列举有序且不同的层号求符号协方差，给出精确比 2、11/9、4/3。用有理数解两种设计的方差相等条件得到 n²/(n²+n+1)。混合函数 n=4 的 s=0.60、16/21、0.93 分别得到 0.808650、1.009651、1.213910。数据完整区分普适上界与特定棋盘达到上界的条件。

```sh
out=$(mktemp -d)
python -B study.py run "$out/odd" --dimensions 4 --budgets 7 --seed 43 --replicates 128 --resamples 127
python -B plot.py "$out/odd/summary.csv" "$out/odd.svg"
python -B boundary.py "$out/boundary"
diff -qr evidence/boundary "$out/boundary"
```

<details>
<summary>深化交叉核算脚本（在最终项目目录运行）</summary>

```python
import csv, collections, math, statistics, itertools
from pathlib import Path
from fractions import Fraction as F
base=Path('evidence/boundary')
for row in csv.DictReader((base/'summary.csv').open()):
    n=int(row['n']); tab=list(csv.DictReader((base/f'raw-n{n}.csv').open()))
    assert len(tab)==len({int(r['replicate']) for r in tab})==4096
    methods=[]
    for m in ('iid','lhs'):
        assert all(int(r[m+'_calls'])==n for r in tab)
        if row['model']=='checker':
            x=[2*int(r[m+'_same_sign'])/n-1 for r in tab]
            # Conditional sign means of each ordered stratum, count ordered distinct pairs.
            mu=[-1 if i+1<=n/2 else 1 if i>=n/2 else 0 for i in range(n)]
            c=F(sum(a*b for i,a in enumerate(mu) for j,b in enumerate(mu) if i!=j),n*(n-1))
            theory=1+(n-1)*c*c
        else:
            share=float(row['share'])
            x=[math.sqrt(share)*float(r[m+'_B'])+math.sqrt(1-share)*float(r[m+'_A']) for r in tab]
            T=F(1,n*n); U=1+F((n+1)**2*(n-1),n**4)
            assert (1-T)/(U-T)==F(n*n,n*n+n+1)
            theory=T*(1-share)+U*share
        methods.append(statistics.variance(x))
    obs=methods[1]/methods[0]
    assert math.isclose(obs,float(row['ratio'])) and math.isclose(float(theory),float(row['theory_ratio']))
    print(row['model'],n,row['share'],round(obs,6),theory)
```

</details>
