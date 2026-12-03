# P04 · 优化模式、错配及等数量锚点布局通过复验

独立内部评审 C，2026-12-03 UTC。冻结提交 `a85a4303a732997a87ec83274b98c4311bfe7030`。根据 git ls-tree 所列 blob 哈希核实复制了限定目录的 93 份文件。生成、拍摄及比较均在临时副本进行。Linux x86_64 6.18.64，Python 3.12.14，Node v24.22.3，NumPy 2.3.5，SciPy 1.17.0，Chromium 156.0.8078.79，Playwright 1.62.0。

**判定：通过。** 原单调性前件已经修正。错配下的错误唯一、边缘全覆盖但真标签组合不可行、参数放宽与锚点布局效应均有独立复现。

## 实际运行

```sh
python -BO -m unittest -v
python -BO experiment.py --out ../../phase
python -BO sensitivity.py --source ../../phase/trials.jsonl --out ../../phase
for f in ../../phase/*; do cmp "$f" "evidence/${f##*/}" || exit 1; done
python -B ../../p04-extra.py
```

优化模式的 13 项单元测试通过，包括造假空标签、截短序列与互斥分类。以 `-O` 重建的 288 条主实验、640 次作者原穷举、1,080 条 V3 改动输入的所有六份数据均与冻结副本逐字节相同。1,704 条相邻参数边、46,008 次边缘集合包含检查通过。再次运行初审的独立半角度格点 oracle，1,000 条随机输入的可行角度区间投影与标签全部相符，494 个唯一、325 个不可行、181 个多解。两点反例 V=e=0 下无解，单独增加 V 或 e 后 2 个标签变唯一，RESEARCH 已明确唯一点数单调性仅适用于原记录可行时。

## V3 独立精确交叉检查

使用离散整角状态图和通用最大值滤波做邻接可达性，再固定整条真标签向前传播单一区间以判联合可行。全部端点、量测带和每步速度预算均为整数，非空区间含整角，每个可行标签可在其上判定。逐行核对 1,080 条的各点标签及四类互斥结果，全部相等。

- 24 条轨迹、648 个点下，首尾两锚/集中五锚的唯一点均为 296，唯一记录均为 2；靠缺口五锚/分散五锚各为 648、24。固定观测和锚点总数仍会出现整条识别率的差异。
- 种子 829，V=6、e=5 唯一但在 21–28 时刻有 8 个错误唯一。种子 826，V=7、e=2 所有 27 个真标签分别落在边缘解集中，但联合不可行：时刻 14 真分支下界 57，时刻 24 真分支上界 −19，需至少 76，而速度预算 70。独立的固定真标签区间传播分别证实两案。
- 该证书准确性以真运动满足所声明速度与误差界为条件。V3 的错配实验恰好刻画了那些条件失效后仍可能输出错误唯一的情况。

## 独立 V3 复核脚本

保存为临时脚本，从项目根目录用 `python -B /tmp/probe.py` 运行。

```python
from collections import defaultdict,Counter
import numpy as np,json
from pathlib import Path
from scipy.ndimage import maximum_filter1d
base={r['seed']:r for r in map(json.loads,open('evidence/trials.jsonl')) if (r['cadence'],r['error'],r['anchors'])==('dropouts',2,'ends')}
layout=json.load(open('evidence/boundaries.json'))['layouts']
tot=Counter()
for row in map(json.loads,open('evidence/sensitivity.jsonl')):
    seed,l,v,e=(row[k] for k in ('seed','layout','speed','error'))
    src=base[seed];inp=src['input'];t=inp['times'];y=np.array(inp['wrapped'])
    labs=src['true_labels'];p=inp['period'];x=src['true_angles']
    anchors={t.index(i):x[t.index(i)] for i in layout[l]}
    z=np.arange(x[0]-v*(t[-1]-t[0]),x[0]+v*(t[-1]-t[0])+1)
    f=[]
    joint=True
    for i,yi in enumerate(y):
        rem=(z-yi)%p
        ok=np.minimum(rem,p-rem)<=e
        if i in anchors:ok &= z==anchors[i]
        low=yi+labs[i]*p-e;high=yi+labs[i]*p+e
        if i in anchors:
            low=max(low,anchors[i]);high=min(high,anchors[i])
        if i:
            radius=v*(t[i]-t[i-1])
            ok &= maximum_filter1d(f[-1],size=2*radius+1,mode='constant',cval=False)
            low=max(low,last_lo-radius);high=min(high,last_hi+radius)
        f.append(ok)
        joint &= bool(low<=high);last_lo=low;last_hi=high
    for i in range(len(t)-2,-1,-1):
        radius=v*(t[i+1]-t[i])
        f[i] &= maximum_filter1d(f[i+1],size=2*radius+1,mode='constant',cval=False)
    lab=[np.unique((z[ok]-yi+e)//p).tolist() for ok,yi in zip(f,y)]
    assert lab==row['feasible_labels']
    bad=[i for i,(allowed,k) in enumerate(zip(lab,labs)) if len(allowed)==1 and k not in allowed]
    outcome='truth_tuple_feasible' if joint else 'rejected' if not lab[0] else 'wrong_singleton_records' if bad else 'excluded_without_wrong_singleton'
    assert bad==row['wrong_singleton_indices'] and row['outcome']==outcome
    tot[(l,v,e,outcome)]+=1
    tot[(l,v,e,'unique')]+=all(len(s)==1 for s in lab)
    tot[(l,v,e,'unique samples')]+=sum(len(s)==1 for s in lab)
    if l=='ends' and (seed,v,e) in [(829,6,5),(826,7,2)]:
        print(seed,v,e,outcome,[t[i] for i in bad],row['true_tuple_conflict'])
for l in layout:
    print(l,'unique samples/records',tot[l,8,2,'unique samples'],tot[l,8,2,'unique'])
print('records',sum(num for (*_,key),num in tot.items() if key not in ['unique','unique samples']))
```
