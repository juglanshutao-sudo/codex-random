# P03 · 最终方法复验

批次 20261201-68f0cdf3。复验任务 /root/audit_method。最终冻结提交 `b5222d747eb40535b51b6e9f7437d5d66dc2d5a0`，原 V1 提交 `d0fe6318c091d35e716593effedc12669cf1e030`。在最终冻结项目目录以 CPython 3.12.14 运行 `python -B -m unittest discover -v`，10 项通过。原独立审查脚本见 [V1 方法评审](method-v1.md)。

**M1 已关闭。** README 开头明确将最大匹配数说明为组合上界。对 F₂ 上全一 2×2 输入重跑 analyze 和 verify，证书给结构秩 2、域上秩 1；该零型在 F₂ 惟一赋值的可达秩确实为 1。三阶循环的同一整数输入在 F₂、F₃ 上的组合上界都为 3，实际秩分别为 2、3，两份证书均验证通过。

**M2 已关闭。** README 列出有限取样容差的数值后果。独立将整数计数 k 从 0 至 1,024 代入 |k/1024−1/(p−1)|≤0.05，F₅、F₁₁、F₃₁ 接受范围分别为 205–307、52–153、0–85。F₃₁ 的零次观测也能通过这项，文中同时保留实际观察 31/1024 和区间。预设判据没有被事后更动。

**原实验与深化。** 重跑 V1 评审的独立子式程序，1,568 个枚举及 12,288 个抽样值全部相符。新 cycles 实验逐字节重建两个文件。另用齐次方程 Ax=0 沿环传播第一项，检查最后回到起点的闭合条件，实现了不同于消元与行列式的域上秩核算。再遍历所有行列因子元组（包含整体缩放重复），对实际矩阵去重，检验每组矩阵集合与原始 CSV 完全相等。20 组共 7,488 条赋值无组内重复。仅看三阶，F₂ 两类赋值各有 1/1 降秩；F₃ 独立为 32/64、因子为 0/32；F₅ 独立为 1,024/4,096、因子为 0/1,024。结论的支撑限定与证明一致。

```sh
out=$(mktemp -d)
python -B ledger.py analyze examples/cancel.json --prime 2 > "$out/cert.json"
python -B ledger.py verify "$out/cert.json"
python -B ledger.py cycles --out "$out/cycles"
cmp evidence/cycle-summary.json "$out/cycles/cycle-summary.json"
cmp evidence/cycle-assignments.csv.gz "$out/cycles/cycle-assignments.csv.gz"
```

<details>
<summary>深化交叉核算脚本（在最终项目目录运行）</summary>

```python
import gzip,csv,math,json
from collections import Counter,defaultdict
from itertools import product
from pathlib import Path
p=Path('evidence')
seen=defaultdict(set); ranks=defaultdict(Counter)
with gzip.open(p/'cycle-assignments.csv.gz','rt') as src:
    for v in csv.DictReader(src):
        mod,n=int(v['prime']),int(v['order']);k=mod,n,v['model']
        d=tuple(map(int,v['diagonal'].split())); s=tuple(map(int,v['cyclic_shift'].split()))
        assert len(d)==len(s)==n and all(0<x<mod for x in d+s)
        assert (d,s) not in seen[k]; seen[k].add((d,s))
        # Ax=0: fixing x_0=1 recursively fixes each next coordinate. Closure yields one kernel dimension.
        t=1
        for a,b in zip(d,s):t=(-a*t*pow(b,-1,mod))%mod
        rank=n-int(t==1);ranks[k][rank]+=1
        assert rank==int(v['field_rank'])
for (p,n,model),hist in ranks.items():
    vals=range(1,p)
    if model=='row_col_factors':
        found=set()
        # Do not gauge-fix. Enumerate redundant factors then deduplicate actual matrices.
        for r in product(vals,repeat=n):
            for c in product(vals,repeat=n):
                found.add((tuple(a*b%p for a,b in zip(r,c)),tuple(r[i]*c[(i+1)%n]%p for i in range(n))))
        assert found==seen[p,n,model]
    else:
        assert sum(hist.values())==(p-1)**(2*n)
    if n==3: print(p,n,model,dict(hist))
print(len(ranks),sum(len(v) for v in seen.values()))
```

</details>
