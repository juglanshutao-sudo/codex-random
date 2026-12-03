# P15 独立复现终验

评审 /root/review_replica，批次 20261202-48b7b984，最终 SHA `681d6628dab27b2f0cc28fb83266d6b1edc49b76`。

**结论：同一精确磁化可隐藏不同内态，后续相同探针可以将其区分，非等权例通过。** 在最终提交重跑原先独立的 625 条新历史、3,125 个压缩后探针与 8,750 条原格。另以每个继电元的阈值直接更新状态，迭代扩展可达状态直至稳定，复得三个系统的可达场-位对分别为 20、27、27。在 H=2，可达位串数为 4、6、6，对应不同磁化数为 3、5、6。

权重 1、2、3 的原历史位串为 110 与 001，磁化同为 0。探针 5/2 仍显示 0、0，探针 3 显示 0、2，探针 1 显示 −6、0，探针 5 后均达饱和磁化 6。将权重改为 1、2、4 后相同两历史起始磁化已为 −1 与 +1。直接以分数检查 35 行事件、13 行端点，场仿射变换、位串恒等、磁化和积分的比例均正确。可达数针对预选九个输入场；仪器精度不足时 1、2、4 的精确值可分性不足以保证实测可辨。

## 重放命令

在最终快照内先运行 V1 的独立评审脚本，再运行下列终验代码。两次命令退出码均为 0，终验脚本的输出附在文末。

```sh
cd /tmp/48b7-snapshots/681d6628dab27b2f0cc28fb83266d6b1edc49b76/relay-memory--48b7b984--p15
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 python -B /workspace/lab-obs/relay-memory--48b7b984--p15/reviews/replica-check.py "$PWD"
report=/workspace/lab-obs/relay-memory--48b7b984--p15/reviews/replica-final.md
awk '/^```python$/{p=1;next} p && /^```$/{exit} p' "$report" | OPENBLAS_NUM_THREADS=1 python -B -
```

```python
import json
from fractions import Fraction as F
d=json.load(open('inputs/observability.json'))
fields=tuple(map(F,d['alphabet']));at=F(d['common_field'])
summ=json.load(open('evidence/observability/summary.json'))
for pop,ref in zip(d['populations'],summ):
    rel=[tuple(F(x[k]) for k in ('beta','alpha','weight')) for x in pop['relays']]
    def step(bits,h): return tuple(1 if h>=a else 0 if h<=b else x for x,(b,a,_) in zip(bits,rel))
    def moment(bits): return sum(w*(2*x-1) for x,(_,_,w) in zip(bits,rel))
    zero=(0,)*len(rel); reachable={(fields[0],zero)}
    while True:
        expanded=reachable|{(h,step(bits,h)) for _,bits in reachable for h in fields}
        if expanded==reachable: break
        reachable=expanded
    choices=[bits for h,bits in reachable if h==at]
    assert [len(reachable),len(choices),len(set(map(moment,choices)))]==[ref[k] for k in ('reachable_field_state_pairs','reachable_at_common_field','distinct_moments')]
    cases=[]
    for path in ('left','right'):
        state=zero
        for h in map(F,pop[path]): state=step(state,h)
        cases.append(state)
    def readout(h): return tuple(moment(step(st,h)) for st in cases)
    print(pop['name'],len(reachable),len(choices),len(set(map(moment,choices))),cases,[list(map(str,readout(h))) for h in (at,F(5,2),F(3),F(1),F(5))])
    assert readout(F(5))[0]==readout(F(5))[1]
import csv
for name in ('events','endpoints'):
    records=list(csv.DictReader(open('evidence/calibration/'+name+'.csv')))
    for row in records:
        assert row['bits']==row['mapped_bits']
        assert F(row['field'])*F(3,2)-F(1,3)==F(row['mapped_field'])
        assert F(row['M'])*F(5,2)==F(row['mapped_M'])
        assert F(row['integral'])*F(15,4)==F(row['mapped_integral'])
    print('exact calibration',name,len(records))
```

## 原始输出

```text
equal 20 4 3 [(0, 1), (1, 0)] [['0', '0'], ['0', '0'], ['0', '2'], ['-2', '0'], ['2', '2']]
one-two-three 27 6 5 [(1, 1, 0), (0, 0, 1)] [['0', '0'], ['0', '0'], ['0', '2'], ['-6', '0'], ['6', '6']]
one-two-four 27 6 6 [(1, 1, 0), (0, 0, 1)] [['-1', '1'], ['-1', '1'], ['-1', '3'], ['-7', '1'], ['7', '7']]
exact calibration events 35
exact calibration endpoints 13
```
