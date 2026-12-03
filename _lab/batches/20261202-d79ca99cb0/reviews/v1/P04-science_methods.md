# P04 · 问题与已有工作独立评审

评审人 science_methods，仅负责研究问题、对照与统计结论。批次 20261202-d79ca99cb0，基线 97116dd09eede742da78bb6a97c09d23a8f444c8，anchored-phase--d79ca99cb0--p04。

## 理论与比较范围

Cucuringu 与 Tyagi 在模运算前加噪声，并在平滑假设下估计干净样本，解缠存在整体平移不确定性。这里使用精确绝对锚和双向速度界，用带状可行集回答观测分支标签是否确定。就近法是合理的局部对照。当前实验的真标签由符合限速、误差与锚点模型的生成器产生，真标签覆盖率可检验实现一致性，不是模型外的置信度。[原论文](https://www.jmlr.org/papers/v21/18-143.html)

## 命令、比较与实测

在项目目录运行 `python -B experiment.py --out /tmp/d79-reviews/methods/rep04`，`diff -qr evidence /tmp/d79-reviews/methods/rep04` 退出 0。288 组记录和 640 个小型穷举均复现。独立重排同一批 24 条缺采样轨迹、相同读数与误差上限 2 的五个精确锚点：

|锚点时刻|整条唯一|唯一量测标签|真标签包含数|
|---|---:|---:|---:|
|0、9、16、27、36|24/24|648/648|648/648|
|0、1、2、3、36|2/24|296/648|648/648|
|0、5、13、25、36|24/24|648/648|648/648|

改用两端锚、固定每个输入的包裹读数，将速度从 8 放宽到 12、16、24，唯一点依次为 296、264、264、65；同样固定读数，将误差界从 2 放宽到 3、4、5，唯一点依次为 296、280、280、280。所有配对均满足旧标签集合被新标签集合包含。另用 P=30、V=1、e=2、读数 0/3/6/9、连续时刻及首点精确锚 0，所有邻接中心差都小于等于 VΔt+2e，但无法连成全局轨迹，程序正确返回 infeasible。

## 发现、影响与复验

分散部署的五个锚把 24 条记录全辨出，集中部署同样五个锚却只辨出 2 条，和首尾锚结果相同。建议将两个同数量布局并列以免把收益归因到锚数。若要核查“误差界放宽只会保留或减少唯一点”，应固定读数后仅改变声明上界；原实验在 e=0 与 e=2 时同时改变读数，不能单独检验这条因果关系。本探针提供对应复验，结论适用于起始可行的输入。

## 独立探针

在项目目录以 Python 执行以下代码。

```python
import sys
sys.path.insert(0,'.')
from phase import solve
import json
from collections import Counter
for anchor_times in [[0,9,16,27,36],[0,1,2,3,36],[0,5,13,25,36]]:
 counts=Counter()
 for line in open('evidence/trials.jsonl'):
  r=json.loads(line)
  if not(r['cadence']=='dropouts' and r['error']==2 and r['anchors']=='quarters'):continue
  record=r['input'];t=record['times'];record['anchors']=[[t.index(i),r['true_angles'][t.index(i)]] for i in anchor_times]
  sol=solve(record);counts['record_unique']+=sol['status']=='unique';counts['sample_unique']+=sum(len(q)==1 for q in sol['labels']);counts['truth_contained']+=sum(k in q for k,q in zip(r['true_labels'],sol['labels']))
 print(anchor_times,dict(counts))
row=dict(period=30,speed=1,error=2,times=[0,1,2,3],wrapped=[0,3,6,9],anchors=[[0,0]])
print('adjacent centres meet local necessary bound',all(abs(b-a)<=row['speed']+2*row['error'] for a,b in zip(row['wrapped'],row['wrapped'][1:])),'global',solve(row)['status'])
from itertools import pairwise
rr=[json.loads(l) for l in open('evidence/trials.jsonl')]
batch=[r['input'] for r in rr if (r['cadence'],r['error'],r['anchors'])==('dropouts',2,'ends')]
for field,levels in [('speed',[8,12,16,24]),('error',[2,3,4,5])]:
 counts=[]; violations=0
 for level in levels:
  sols=[solve({**r,field:level})['labels'] for r in batch]
  counts.append(sum(len(s)==1 for z in sols for s in z))
  if level!=levels[0]:
   violations+=sum(not set(a)<=set(b) for u,v in zip(last,sols) for a,b in zip(u,v))
  last=sols
 print(field,levels,'same observations, unique sample counts',counts,'violations',violations)
```
