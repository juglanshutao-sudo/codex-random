# P01 · 独立复现与存储预算反例

冻结版本 `97116dd09eede742da78bb6a97c09d23a8f444c8`。评审 C，独立内部复现，2026-12-02 UTC。Linux x86_64 6.18.64，Python 3.12.14，Node v24.22.3，NumPy 2.3.5，SciPy 1.17.0，Chromium 156.0.8078.79，Playwright 1.62.0。按该 SHA 的 ls-tree 清单校验各文件 Git blob 哈希并复制到独立临时目录，所有重跑写在临时副本。下列命令从对应课题根目录运行。

## 复现

```sh
node evidence/v0.cjs > /tmp/window-v0.json
node verify.cjs > /tmp/window-v1.json
cmp evidence/v0.json /tmp/window-v0.json
cmp evidence/v1.json /tmp/window-v1.json
python evidence/capture.py
```

两份 JSON 逐字节一致，含 570 次 DP 查询、8,194 次候选计划实测和 18 组偏移数据。Chromium 1440×1000 与 390×844 的键盘、负载切换、预测偏移、显示槽数测试通过。回环 HTTP 需要允许本机套接字。

## 独立复算与挑战

闭式逐边计数独立于项目的递推与执行器。对于段 [a,b)，第 i 级参与的重算趟数为 ceil((b−1−i)/W)，末级权重为零。对每个分区把这些权重与对应的成本相乘求和，再遍历所有分区。使用新种子 417821、链长 2–12 的八种取值、1/2/64/128 成本、所有 K/W 组合，3,592 项查询、309,760 个分区全部通过。默认均匀/聚集/尖峰最优计数分别为 144/416/312。

改变同一总槽数在两类内存中的分配产生有意义的反例。尖峰下 4+4 用 312 项，5+3 用 293 项，少 6.09%。相同调整在均匀负载上把 144 变为 146，聚集负载上把 416 变为 429。固定总槽数与分别固定 K/W 是两个优化问题。原实验已限定 K/W，故未发现反驳其 DP 的证据。所有指标都是逻辑重算项或槽位，无法直接推及运行时间和总进程内存。

**验收判据。** 使用逐边 oracle 时计数应精确相等，所有 3,592 次查询均应达到枚举最小值。若将结论扩为仅给总槽数，须再枚举 K/W 的全部合法配置并报告逐负载最小值。保留固定 4+4 的基线和 15% 双场景联合假说失败的原记录。

## 独立探针完整源码

将以下代码保存到临时文件 `/tmp/reproduce_P01.py`，从课题根目录运行 `python -B /tmp/reproduce_P01.py`。

```python
from pathlib import Path
from itertools import combinations
import subprocess, json, random
from functools import cache
d=Path.cwd()
randomizer=random.Random(417821)
cases=[]
for n in [2,3,4,5,7,9,11,12]:
    for _ in range(8):
        c=[randomizer.choice([1,1,2,64,128]) for i in range(n)]
        cases.extend((c,k,w) for k in range(1,n+1) for w in range(1,n+1))
wide=[(kind,k,w) for kind in ['cluster','spikes','uniform'] for k,w in [(k,8-k) for k in range(1,8)]]
js="""const fs=require('fs'),e=require('./engine.js'),[cases,budgets]=JSON.parse(fs.readFileSync(0)); const run=(c,k,w)=>{let cuts=e.schedule(c,k,w,'optimal');return [cuts,e.execute(c,cuts,w).terms]};console.log(JSON.stringify([cases.map(args=>run(...args)), budgets.map(([p,k,w])=>run(e.profile(p),k,w))]));"""
out, budgets=json.loads(subprocess.check_output(['node','-e',js],cwd=d,input=json.dumps([cases,wide]).encode()))
plans=0
for (cost,k,w),(cuts,measured) in zip(cases,out):
    n=len(cost)
    @cache
    def loss(a,b):
        return sum(c*((b-i-1+w-1)//w) for i,c in enumerate(cost[a:b],a))
    def score(cuts): return sum(loss(a,b) for a,b in zip([0,*cuts],[*cuts,n]))
    candidates=list(combinations(range(1,n),k-1))
    vals=[score(S) for S in candidates]
    assert measured==min(vals)==score(cuts[1:])
    plans+=len(vals)
print('DP queries',len(cases),'explicit partitions',plans)
for x,y in zip(wide,budgets):
    print(*x,y[1])
```
