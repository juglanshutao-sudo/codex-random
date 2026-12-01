# P04 独立方法与实现评审

评审任务 `/root/research_methods`，轮次 V1，源代码及归档数据版本 `1a97304293c88599b398e2d320c6872906ed9a22`。核对了 `evidence/v1-code.sha256`，审阅了 `model.py`、`study.py`、`lotline.py`、`test_lotline.py`、`docs/{method,protocol,results}.md` 和 `evidence/study/`。评审环境为 Linux、Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0。

**判定**　V1 注册问题的调度、配对、汇总和决策通过。实测范围内未发现需要修复的方法错误。此结论针对模拟器的同速收银台与指定路由规则。

**事件与信息**　我独立写了按到达和完成时间推进的日历模型，用实体等待队列处理公共 FCFS 与各台队列，保留同刻先完成再到达的次序。50 个新种子、1 至 5 台收银机、每轮 100 人，两种策略共计 10,000 次逐人比对。新工作负载含同时抵达、同时完成和相同队长，开工时刻和服务台 ID 全部相符。主模拟器中公共队的“最早空台”与无换队、无弃队、同速的实体 FCFS 等价。分列路由只读取可见队长，未按新顾客或在排顾客的服务量选线。每个反事实使用相同的顾客记录，分析保留等待为零以及最终到达后才开工的顾客。

**统计**　从 432 行配对重复核对九组平均 p95 差与公共队使个体等得更久的比例。主单元重新取得 1.649475656 分钟。按 1,999 次重复级重采样，最近秩区间为 [1.555034050, 1.747745340] 分钟。附加的配对 t 区间为 [1.548033493, 1.750917820]，方法改变后仍高于 0.25 分钟。独立用 Erlang-B 递推换算 Erlang-C，三档稳态均值都在既有区间之内。均值校准无法单独验证 95 分位或混合服务分布。48 次重复共享跨单元基础随机数，研究以单元内配对估计为主，未将跨单元观测当成独立样本。既有结果估计有限观察长度上的重复均值，尚不能解释为已证明稳态的尾分位数。

## 实际检查命令与输出

以下命令在上述提交的项目目录运行，输出随后保留。

```bash
OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python - <<'PY'
import csv, math, random
from collections import deque
from statistics import fmean
import numpy as np
from scipy.stats import t
from model import Basket,simulate,workload
from study import interval

def calendar(jobs,c,mode):
    starts=[None]*len(jobs)
    available=[None]*c
    waiting=deque()
    lines=[deque() for _ in range(c)]
    index=0
    def start(i,s,now):
        starts[i]=(s,now)
        available[s]=now+jobs[i].work
    def pick(ids,u):
        return ids[math.floor(u*len(ids))]
    while index<len(jobs) or any(x is not None for x in available):
        now=min([x for x in available if x is not None]+([jobs[index].arrival] if index<len(jobs) else []))
        for s,end in enumerate(available):
            if end==now:
                available[s]=None
                if mode=='shortest' and lines[s]:
                    start(lines[s].popleft(),s,now)
        while mode=='pool' and waiting and None in available:
            i=waiting.popleft()
            start(i,pick([s for s in range(c) if available[s] is None],jobs[i].tie),now)
        while index<len(jobs) and jobs[index].arrival==now:
            i=index; index+=1
            if mode=='pool':
                idle=[s for s in range(c) if available[s] is None]
                if idle: start(i,pick(idle,jobs[i].tie),now)
                else: waiting.append(i)
            else:
                sizes=[len(q)+int(available[s] is not None) for s,q in enumerate(lines)]
                s=pick([s for s in range(c) if sizes[s]==min(sizes)],jobs[i].tie)
                if available[s] is None:start(i,s,now)
                else:lines[s].append(i)
    return starts
checks=0
for seed in range(50):
    rng=random.Random(seed)
    c=1+seed%5
    now=0
    jobs=[]
    for i in range(100):
        now+=rng.choice([0.,0.,.25,1.])
        jobs.append(Basket(now,rng.choice([.25,1.,3.]),rng.random()))
    for mode in ('pool','shortest'):
        expected=calendar(jobs,c,mode)
        got=simulate(jobs,c,mode)
        assert [(v.server,v.start) for v in got]==expected
        checks+=len(jobs)
print('calendar server/start comparisons incl simultaneous arrivals/departures',checks)
rows=list(csv.DictReader(open('evidence/study/replications.csv')))
summary=list(csv.DictReader(open('evidence/study/summary.csv')))
for row in summary:
    ss=[r for r in rows if r['law']==row['law'] and r['load']==row['load']]
    ds=[float(r['shortest_p95'])-float(r['pool_p95']) for r in ss]
    assert len(ds)==48 and fmean(ds)==float(row['delta'])
    assert sum(int(r['pool_slower_count']) for r in ss)/(48*3000)==float(row['pool_slower_fraction'])
    if row['law']=='mixed' and row['load']=='0.8':
        se=np.std(ds,ddof=1)/math.sqrt(len(ds))
        print('primary mean and independent paired t interval',fmean(ds),*(fmean(ds)+np.array([-1,1])*se*t.ppf(.975,47)))
        rng=random.Random('20261201/mixed/0.8/paired')
        draws=sorted(fmean(rng.choices(ds,k=48)) for _ in range(1999))
        assert (draws[49],draws[1949])==(float(row['ci_low']),float(row['ci_high']))
        print('paired bootstrap nearest rank',draws[49],draws[1949])
print('matched cells and replications',len(summary),len(rows))
for r in csv.DictReader(open('evidence/study/calibration.csv')):
    rho=float(r['load']); a=3*rho
    b=1.
    for s in range(1,4):b=a*b/(s+a*b)
    exact=b/(1-rho+rho*b)/(3*(1-rho))
    assert abs(exact-float(r['analytical']))<1e-13
    assert float(r['ci_low'])<exact<float(r['ci_high'])
    print('Erlang-B recurrence to C',rho,exact)
PY
```

```text
calendar server/start comparisons incl simultaneous arrivals/departures 10000
primary mean and independent paired t interval 1.64947565609463 1.5480334925719477 1.7509178196173123
paired bootstrap nearest rank 1.5550340504175655 1.7477453401652976
matched cells and replications 9 432
Erlang-B recurrence to C 0.55 0.21716430086474142
Erlang-B recurrence to C 0.8 1.0786516853932588
Erlang-B recurrence to C 0.92 3.5527545259879334
```
