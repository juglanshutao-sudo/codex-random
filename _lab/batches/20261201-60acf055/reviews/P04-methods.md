# P04 方法与实现独立审查

审查任务 `/root/methods`，作者 `/root/p04`。检查冻结 V1 `11fcc160708601654408edc3002e25123930e92f`。按批次 proposals.json P04 与 docs/protocol.md 核查相同正常班次预算、吸收边界、窗口与条件分母、选择和前沿、预注册负结果。确定性策略共用上限的注册实验通过，实际风险匹配对解释有重要影响。

在冻结目录运行 `python3 -B -m unittest discover -s validation -v`，7 项通过。运行 `python3 -B alarm.py study examples/shift.json --fractions --out /tmp/review-60-methods-p04/exact`，另执行 `python3 -B /tmp/review-60-methods-p04/oracle.py /tmp/review-60-methods-p04/exact`。下附脚本从终点各存活状态的生存概率 1 反向递推到初始状态，再对三处窗口端点作差；全程用整数共分母。36 工况的 1,080 行候选的 8 项概率全部精确一致。用两两支配检查核对每个 Pareto 标志，用正常班次独立选择最小合规阈值。注册网格内 CUSUM 胜 32、平 4。

**P04-M01 · 重要范围敏感性。** 默认规则实际误报分别为 4.761719% 和 3.381863%，原稿已说明。为检验短高脉冲结果是否依赖剩余预算，审查对每族相邻阈值做 *事后* 检查。在班次开始时按固定概率选较敏感的那个阈值，以 w=(0.05−保守误报)/(敏感误报−保守误报) 确保每族的真实正常误报恰为 5%。CUSUM 选择 5 分的概率为 0.05055550，其余用 6 分。游程选择 2 的概率为 0.06027345，其余用 3。分别混合**无条件**窗口首报与入窗概率后再求比。结果如下。

|变化工况|匹配后 CUSUM 条件检出|匹配后游程条件检出|
|---|---:|---:|
|p=.4，12 件|0.5594680891|0.4040098294|
|p=.9，3 件|0.7456818500|0.7468998373|

后者改变排序。建议作为事后敏感性呈现，区分确定性同上限和随机选阈值的同实际误报；预注册 H2 在原比较下仍被反驳。混合不是对单条产品观测随机决策，权重仅由正常工况确定。这里比较条件概率仍各自以该规则到窗口前的存活群体为分母。

以下独立脚本保存为上列 `oracle.py` 可重放。

```python
import csv,sys
from collections import defaultdict,Counter
from fractions import Fraction as F
from functools import cache
from pathlib import Path
from math import lcm

root=Path(sys.argv[1])
with (root/'candidates.csv').open() as f: cases=list(csv.DictReader(f))
@cache
def survive(probs, family, h):
    if h=='off': return F(1)
    h=int(h); scale=lcm(*(p.denominator for p in probs))
    # Terminal survival equals 1 in every live state. Work backwards to state 0.
    values=[1]*h+[0]
    for p in reversed(probs):
        a=int(scale*p)
        if family=='run':
            values=[a*values[i+1]+(scale-a)*values[0] for i in range(h)]+[0]
        else:
            values=[a*values[min(i+2,h)]+(scale-a)*values[max(i-1,0)] for i in range(h)]+[0]
    return F(values[0],scale**len(probs))
groups=defaultdict(list); wins=Counter()
for r in cases:
    p=F(r['p']); n=int(r['length']); family=r['family']; h=r['threshold']
    baseline=(F('0.10'),)*40
    probs=baseline[:10]+(p,)*n+baseline[10+n:]
    b,w,e=[survive(probs[:t],family,h) for t in (10,10+n,40)]
    expected=(1-survive(baseline,family,h),1-b,b,b-w,(b-w)/b,w/b,w-e,e)
    fields=('null_fa','early','entered','window','conditional','miss_conditional','late','no_alarm')
    assert expected==tuple(F(r[k]) for k in fields)
    groups[p,n].append((r,expected[0],expected[4]))
for (p,n),rows in groups.items():
    for r,risk,power in rows:
        dominated=any(x<=risk and y>=power and (x<risk or y>power) for _,x,y in rows)
        assert int(r['pareto'])==int(not dominated)
    point={}
    for fam in ('cusum','run'):
        out=[(r,risk,power) for r,risk,power in rows if r['family']==fam]
        selected=min((r for r,risk,_ in out if risk<=F(1,20)),key=lambda r: int(r['threshold']) if r['threshold']!='off' else 999)
        assert [r['threshold'] for r,_,_ in out if r['selected']=='1']==[selected['threshold']]
        point[fam]=F(selected['conditional'])
    wins['C' if point['cusum']>point['run'] else 'R' if point['cusum']<point['run'] else 'tie']+=1
    if (p,n) in [(F('.4'),12),(F('.9'),3)]:
        for fam,lo,hi in [('cusum','6','5'),('run','3','2')]:
            a,b=[next(r for r,_,_ in rows if r['family']==fam and r['threshold']==h) for h in (lo,hi)]
            w=(F('.05')-F(a['null_fa']))/(F(b['null_fa'])-F(a['null_fa']))
            mix=lambda k: (1-w)*F(a[k])+w*F(b[k])
            assert mix('null_fa')==F('.05')
            print(p,n,fam,'mixture power',float(mix('window')/mix('entered')))
print('verified rows',len(cases),'grid',len(groups),'rankings',dict(wins))
```
