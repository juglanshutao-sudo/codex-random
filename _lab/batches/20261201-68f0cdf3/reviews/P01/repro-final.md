# P01 · 旋树迁徙 · 最终冻结版复现与反例

评审人 `/root/audit_replication`，复验时间 2026-12-02 UTC，Linux/CPython 3.12.14。最终提交 `947b80502a154dc154debc3a09097f30351fe3ee`，V1 对照 `d60aa07d0f502ddff2f9eb50497c33bf5dc8bb27`。从 `/workspace/frozen68/final/P01/` 下的项目目录运行命令，输出写在临时目录。

**正式结论：通过。** 原 H1、H2 在冻结条件内仍成立。新增的三键定价分布通过独立前向计数核验。10 项测试通过，原始排列 CSV、30 条工作负载及汇总重新生成后逐字节等同最终档案，也等同 V1 冻结件。

```sh
python3 -B -m unittest discover -q
python3 -B experiment.py /tmp/rvfin68_1
for f in all-orders.csv.gz experiment.json workloads.jsonl; do cmp "evidence/$f" "/tmp/rvfin68_1/$f" || exit 1; done
python3 -B price_frontier.py 16 16 16 > /tmp/rvfin68_1/p16
python3 -B price_frontier.py 4 4 4 --price 5/3 > /tmp/rvfin68_1/pc
cmp evidence/price-16.json /tmp/rvfin68_1/p16
cmp evidence/threshold.json /tmp/rvfin68_1/pc
```

重新执行 V1 报告中的独立脚本，三键各四次、单位价格的胜/平/负为 10/20/34,620。单旋价格 5/3 时为 0/10/34,640，升到 2 后 34,650 个排列全负。31 键分组成本 372，固定成本 1,032，八个洗牌都超过 2,400。另以输入 `{"size":3,"trace":[1,9]}` 执行 `splay.py INPUT --through 1`，实测退出 2，准确指向无效的第二个键。

我另按已使用的三个键数递增计算前缀多项式，用末键记录一次转移的新距离。系数以 80 位分段储存，每种部分直方图的序列都能通过固定后缀注入最终序列集合，其总数小于 2⁸⁰。与项目的反向递归逐桶比较，每键 16 次共有 62 个非空旋转数桶，最小 3、最大 64。48!/(16!)³ = 1,355,345,464,406,015,082,330。单位价胜 3,083,511,235,314，平 4,466,938,830,900，负 1,355,345,456,855,565,016,116。深化结论只覆盖三键、指定初始根、指定访问多重集与操作计价。

## 独立复算脚本

将以下代码保存为 `/tmp/final-P01.py`，在项目目录执行 `python3 -B /tmp/final-P01.py`。原主实验已另用同目录 [V1 审查脚本与实测记录](repro-v1.md) 回算。

```python
import json
from itertools import product
from math import factorial
data=json.load(open('evidence/price-16.json'))
# Prefix transfer; coefficient of 2**(80*r) counts words costing r rotations.
B=80
poly={(0,0,0):(0,1,0)}
for state in product(range(17), repeat=3):
    if not sum(state): continue
    end=[]
    for k in range(3):
        if state[k]==0:
            end.append(0)
            continue
        prev=list(state)
        prev[k]-=1
        t=poly[tuple(prev)]
        end.append(sum(value << (B*abs(k-j)) for j,value in enumerate(t)))
    poly[state]=tuple(end)
z=sum(poly[16,16,16])
hist={}
while z:
    k=len(hist)
    hist[k]=z%2**B
    z//=2**B
hist={r:c for r,c in hist.items() if c}
assert sum(hist.values())==factorial(48)//factorial(16)**3 < 2**B
assert hist=={v['rotations']:v['orders'] for v in data['histogram']}
print(len(hist),sum(hist.values()),min(hist),max(hist))
print([sum(c for r,c in hist.items() if ((48+2*r>80)-(48+2*r<80))==v) for v in (-1,0,1)])
```
