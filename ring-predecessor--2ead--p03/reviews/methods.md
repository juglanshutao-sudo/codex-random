# P03 环上前像普查 · 方法与实现独立审查

审查者 `/root/research_method`，于 2026-12-03 使用同一云机独立重建基线和附加探针。审查者未实现或修改项目代码。本记录绑定下列V1源码与数据。环境为 Linux、CPython 3.12.14。

**结论：在声明范围内获得支持。** 闭环计数使用固定格点 0 和邻域拼接，不取旋转等价类。对照使用同一规则、同一目标，但允许开链两侧自由取值，因而初态空间是闭环的四倍。两种逐目标直方图另从各自的全部初态正向生成。开链值大于闭环值可以度量忽略周期边界的影响，不能据此衡量两个估计器在同一物理模型上的预测精度。长度 1–6 和全部 256 规则皆列出，在其声明的样本空间内没有筛掉反例。论文级一般结论还依赖闭合游走和标号前像间的双射。

**独立方法。** 令规则写成四个二元参数所定义的仿射函数。对环的 n 个初态位、开链的 n+2 个初态位分别列 GF(2) 方程。独立按位异或消元，矛盾给零个解，否则解数为 2 的零空间维数次方。长度 1、2 时相同变量再次出现按异或消去。16 个仿射规则，各取长度 1、2、7、17、31、128，每次查询一份伪随机目标、一份由该帧正向生成的目标及两种常值目标，共计 384 次查询（包含重复用例）。两种边界的计数全部吻合，316 次有解查询均由独立仿射演化式重放。此附加核验专用于仿射规则；作者全规模有限普查另包括非线性规则。

**原始结果。** 重跑 `experiment.py` 后，三份输出与入库数据逐字节相同。1,536 组、32,256 个目标，18,534 个有解目标均能生成证人，开链有解而闭环无解计 7,122 个。没有发现需修正的方法性问题。

```sh
python -B experiment.py /tmp/ring-methods-replay
cmp evidence/targets.csv.gz /tmp/ring-methods-replay/targets.csv.gz
cmp evidence/groups.csv /tmp/ring-methods-replay/groups.csv
cmp evidence/summary.json /tmp/ring-methods-replay/summary.json
python -B -m unittest -q
```

## 受审文件 SHA-256

```text
268ad4d064103347a3dbd8d1f362487d4a8385d249257807dd0366454405a531  ring.py
c7f884bee8273fc5e2b45e00603a8c1e55da60edc087223fa1421979a95f3947  transfer.py
ab7ab6f24ed1eb0d145b2c523b172c3cadb3a0c95a4435d863a7eae7210c99a8  oracle.py
a823f555ac17ec104749dd23aba320ba318fa9305f243acb5ace9bbafe406056  experiment.py
26aa78b177839ae04a5b303614d91b1b843fb165418be3ef5b1dc89db551fadc  test_cli.py
8fa17c48d7e211130f1fa2819152ac9c75c7f70eb9894f59126c0bcf43961998  evidence/summary.json
```

## 附加探针

以下各段可分别保存为临时 Python 文件，在项目根目录用 `PYTHONPATH=. python -B /path/to/probe.py` 运行。原始输出中的比较均由断言执行。

<details><summary>核验程序1</summary>

```python
from collections import Counter
from itertools import product
from random import Random
from ring import query
rng=Random(73931); stats=Counter()
def rank_count(n,m,l,c,r,k,target,closed):
    piv={}
    for i,ch in enumerate(target):
        v=0
        for j,a in enumerate((l,c,r)):
            if a:
                index=(i-1+j)%m if closed else i+j
                v ^= 1<<index
        b=int(ch)^k
        while v:
            lead=v.bit_length()-1
            if lead not in piv:
                piv[lead]=(v,b)
                break
            u,d=piv[lead]; v ^= u; b ^= d
        else:
            if b: return 0
    return 1<<(m-len(piv))
def evolve(state,l,c,r,k):
    n=len(state)
    return ''.join(str((int(state[(i-1)%n])*l)^(int(state[i])*c)^(int(state[(i+1)%n])*r)^k) for i in range(n))
for l,c,r,k in product(range(2),repeat=4):
    rule=sum((((l*((j>>2)&1))^(c*((j>>1)&1))^(r*(j&1))^k)<<j) for j in range(8))
    for n in (1,2,7,17,31,128):
        a=''.join(str(rng.randrange(2)) for _ in range(n))
        for target in (a,evolve(a,l,c,r,k),'0'*n,'1'*n):
            out=query(rule,target,1,True)
            periodic=rank_count(n,n,l,c,r,k,target,True)
            free=rank_count(n,n+2,l,c,r,k,target,False)
            assert (int(out['closed']),int(out['open']))==(periodic,free)
            if periodic: assert evolve(out['witness'],l,c,r,k)==target
            else: assert out['witness'] is None
            stats['queries']+=1; stats['replayed']+=bool(periodic)
print(dict(stats))
```

</details>

```text
{'queries': 384, 'replayed': 316}
```
