# P03 · 消去秩册 · 最终冻结版复现与反例

评审人 `/root/audit_replication`，复验时间 2026-12-02 UTC，Linux/CPython 3.12.14。最终提交 `b5222d747eb40535b51b6e9f7437d5d66dc2d5a0`，V1 对照 `d0fe6318c091d35e716593effedc12669cf1e030`。从 `/workspace/frozen68/final/P03/` 下的项目目录运行命令，输出写在临时目录。

**正式结论：通过。** 原二阶抵消命题、四阶循环实验和上三角对照仍获支持。新增奇偶循环的可达秩和逐组精确分母通过核向量递推独立复核。10 项测试通过。重建的五份数据及结果文件均与最终档案逐字节一致，其中三份原主实验文件亦与 V1 冻结本逐字节一致。

```sh
python3 -B -m unittest discover -q
python3 -B ledger.py study --out /tmp/rvfin68_3a
python3 -B ledger.py cycles --out /tmp/rvfin68_3b
for f in /tmp/rvfin68_3[ab]/*; do cmp "$f" "evidence/${f##*/}" || exit 1; done
python3 -B ledger.py verify evidence/odd-f2.json
python3 -B ledger.py verify evidence/odd-f3.json
```

V1 审查脚本再运行后，1,568 个二阶矩阵和 12,288 个四阶样本的秩与独立行列式计算全部相符。F₃/F₅/F₇ 全非零二阶降秩计数为 8/64/216。四阶独立边赋值在 F₅/F₁₁/F₃₁ 中分别降秩 231/120/31 次，每组 1,024 次。因子组全降秩，三角组全满秩。

对新面板，我直接从归档的对角及移位边权取值计算齐次方程。从任意 x₀=1 起顺推 xᵢ₊₁=−dᵢxᵢ/sᵢ，绕一周返回 1 时存在一维核，否则核为零。20 组、7,488 行全部吻合。核对每组矩阵唯一性、组内赋值总数及行列式。三阶因子模型的降秩数在 F₂/F₃/F₅ 依次为 1/1、0/32、0/1,024；三阶独立模型依次为 1/1、32/64、1,024/4,096。同一整数三阶矩阵的两张证书均通过，F₂ 和 F₃ 的结构秩均 3，域上秩分别 2 和 3。该奇偶结论依赖恰有对角及一条循环移位、所有标记边非零、素数域上的精确运算。

## 独立复算脚本

将以下代码保存为 `/tmp/final-P03.py`，在项目目录执行 `python3 -B /tmp/final-P03.py`。原主实验已另用同目录 [V1 审查脚本与实测记录](repro-v1.md) 回算。

```python
import csv,gzip
from collections import Counter
from math import prod
seen=set()
groups=Counter()
for row in csv.DictReader(gzip.open('evidence/cycle-assignments.csv.gz','rt')):
    p,n,m=int(row['prime']),int(row['order']),row['model']
    d=tuple(map(int,row['diagonal'].split()))
    s=tuple(map(int,row['cyclic_shift'].split()))
    key=(p,n,m,d,s)
    assert key not in seen and len(d)==len(s)==n and all(0<v<p for v in (*d,*s))
    seen.add(key)
    # In the kernel row i enforces x[i+1]=-d[i]/s[i] * x[i]; traverse one cycle.
    terminal=1
    for a,b in zip(d,s):
        terminal=(-terminal*a*pow(b,-1,p))%p
    deficient=(terminal==1)
    assert int(row['field_rank'])==n-int(deficient)
    assert int(row['det_mod'])==(prod(d)+(-1)**(n-1)*prod(s))%p
    if m=='row_col_factors':
        assert prod(d)%p==prod(s)%p
    groups[p,n,m,deficient]+=1
conditions={(p,n,m) for p,n,m,_ in groups}
for p,n,m in conditions:
    q=p-1
    tot=sum(groups[p,n,m,flag] for flag in (False,True))
    assert tot==q**(2*n-int(m=='row_col_factors'))
    count=groups[p,n,m,True]
    assert count==(q**(2*n-1) if m=='independent' else tot*int(n%2==0 or p==2))
    if n==3: print(p,n,m,count,tot)
print(len(conditions),len(seen))
```
