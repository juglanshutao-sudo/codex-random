# P03 终版独立复验

P11，2026-12-01 UTC。目标版本 `d04af2c506/backfill-lane--a9f31e--p03`；前次独立审查版本 `f892e5c338`。两个版本的调度器 backfill.py 字节相同。此轮重点为新增共同窗口积分与追加作业的 160 组构造。CPython 3.12.14，同模型家族内独立任务。冻结源未改。

```sh
cd /workspace/a9-frozen/d04af2c506/backfill-lane--a9f31e--p03
export PYTHONDONTWRITEBYTECODE=1
out=/tmp/p11-review-p03-final
mkdir -p "$out"
python -m unittest -v
python stress.py --out "$out"
python backfill.py replay examples/follower.csv --capacity 4 --out "$out/follower"
cmp evidence/common-horizon.csv "$out/common-horizon.csv"
cmp evidence/follower-grid.csv "$out/follower-grid.csv"
diff -rq evidence/follower "$out/follower"
```

7 个测试通过。两个 CSV 与五作业轨迹逐字节相同。共同窗口 CSV 的 SHA-256 为 `20387b2aeeaa6cff22a8870e06fb8df2cc133188fef119cc87032ea27ed10630`。相图 CSV 的 SHA-256 为 `13522820454468e7ff69f1b7c0fc4167eabbb2c887a159991e64306c93611790`。

## 独立检验

对 192 对轨迹，以每个实际槽号和每个整数时刻构造占用集合，检查同一槽拍无重复，数集合元素核算积分，提交工作减该数核算剩余量。逐对比对忙碌槽拍、占用率与剩余量，全部吻合。主条件重新计算为平均提升 **8.2768358555 个百分点**。边界为半开窗口 [0,最后提交时刻)；最后一份刚提交作业的工作量计入剩余量。

用我在 V1 审查中独立编写的逐拍解释器枚举追加 D 的 160 组参数，并比对 EASY 所有五个开工时刻、排空时刻和每次承诺。3 槽、18 拍时 H 准时在 t=4 启动，B 却等 C 至第 19 拍，D 于第 20 拍才启，EASY 排空 38 对 FIFO 25；90 槽拍不变。进一步逐行核对相图的符号，4 槽全胜，1–3 槽且时长不超过 13 拍全胜、超过 13 拍全负；正好 79/0/81。13/14 转折处包含等于预约边界的作业，符合半开时间语义。

以下是当次独立验证代码。将 Python 段保存至临时目录 oracle.py 后从冻结目录运行 `PYTHONPATH=. python /tmp/p11-review-p03-final/oracle.py`。

```python
from random import Random
from backfill import Job,simulate

def tick(jobs,cap):
    running=[]; waiting=[]; starts={}; promises=[]
    for t in range(max(j.arrival for j in jobs)+sum(j.duration for j in jobs)+1):
        running=[(j,s) for j,s in running if s+j.duration>t]
        waiting.extend(j for j in jobs if j.arrival==t)
        def free_at(q): return cap-sum(j.width for j,s in running if s+j.limit>q)
        while waiting and waiting[0].width<=free_at(t):
            j=waiting.pop(0); running.append((j,t)); starts[j.id]=t
        if waiting:
            h=waiting[0]
            promise=next(q for q in range(t+1,max(s+j.limit for j,s in running)+1) if free_at(q)>=h.width)
            promises.append((h.id,promise))
            for j in waiting[1:]:
                if free_at(t)<j.width: continue
                if t+j.limit>promise and free_at(promise)-j.width<h.width: continue
                running.append((j,t)); starts[j.id]=t; waiting.remove(j)
        if len(starts)==len(jobs): return starts,promises
    raise AssertionError
import csv
from pathlib import Path
from statistics import mean
from backfill import generate,read_jobs
grid=list(csv.DictReader(open('evidence/follower-grid.csv')))
base=read_jobs(Path('examples/reservation.csv'))
for r in grid:
    w,d=int(r['width']),int(r['duration'])
    jobs=base+[Job('D',1,w,d,d)]
    starts,promises=tick(jobs,4)
    assert all(starts[j.id]==int(r['easy_start_'+j.id]) for j in jobs)
    assert max(starts[j.id]+j.duration for j in jobs)==int(r['easy_horizon'])
    assert all(starts[j]<=t for j,t in promises)
    assert (int(r['delta_horizon'])<0)==(w==4 or d<=13)
    assert int(r['delta_horizon'])!=0
assert len({(r['width'],r['duration']) for r in grid})==160
windows=list(csv.DictReader(open('evidence/common-horizon.csv')))
diffs=[]
for r in windows:
    jobs=generate(int(r['seed']),240,float(r['load']),float(r['wide_share']),int(r['limit_factor']))
    cutoff=int(r['last_arrival']); total=sum(j.width*j.duration for j in jobs)
    for policy in ['fifo','easy']:
        runs,_=simulate(jobs,8,policy)
        occupied=set()
        for run in runs:
            for t in range(run.start,run.end):
                if t<cutoff:
                    for s in run.slots:
                        assert (t,s) not in occupied
                        occupied.add((t,s))
        assert len(occupied)==int(r[policy+'_busy_slot_ticks'])
        assert total-len(occupied)==int(r[policy+'_remaining_slot_ticks'])
        assert len(occupied)/(8*cutoff)==float(r[policy+'_prefix_util'])
    if (r['load'],r['wide_share'],r['limit_factor'])==('0.95','0.25','1'):
        diffs.append(float(r['easy_prefix_util'])-float(r['fifo_prefix_util']))
print('160 grid rows and 192 window pairs verified; main delta pp',100*mean(diffs))
```

**结论**：V2 独立核清了分母混杂，V3 正确演示单一后续作业可使排空利用率反转。支持预注册范围内结论与新增的事后敏感性分析。相图使用单一四作业骨架，79/160 仅代表其枚举网格。前次审查的独立 3 槽五作业反例进一步表明效应并非只出现在该骨架。不建议将固定截止点或枚举组占比解释为生产环境规律。
