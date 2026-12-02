# P04 冻结 V3 资料与结论复验

独立评审甲 `/root/science_sources`，2026-12-01 UTC；未参与产品修改。冻结提交 `54feda50fd6062c8706c337e0859d36c693d90c4`，项目树 `eab216f155c5cfefe186c0417c10a13839ef10b1`。Linux x86_64、Python 3.12.14、SciPy 1.17.0、NumPy 2.3.5。前次审查及原登记指标独立计算程序见同目录 [V1 报告](sources.md)。

**结论：通过。** 原先的三个模拟与预测参照和 V1 登记问题未改变。V3 从原始种子表重算 H1，服务均差 +44.9985 个百分点、成本 −32.7485，24 个种子在翻相首周期均反驳“两项都不差”。新指标在 docs/recovery-protocol.md 明确另列探索性协议，规定自翻相起连续 12 期期末无欠单、终点删失及受限平均；两段提前期均固定。文档对在途和积欠同时变化的解释符合前次评审边界。[Stockpyl](https://stockpyl.readthedocs.io/en/latest/tutorial/tutorial_sim.html) · [OR-Gym](https://raw.githubusercontent.com/hubbs5/or-gym/master/or_gym/envs/supply_chain/inventory_management.py) · [季节朴素定义](https://otexts.com/fpptr/simple-methods.html)

从压缩逐期源表独立使用 12 项滑动和寻找首次满足事件，核对整张 72 案例表（含事件日期、删失和 48 期观察）。均值/同季/修正分别确认 0/24、24/24、18/24，待时中位数与受限平均均与 README 相符。追查确认后的后续行，同季有 10 条、修正有 15 条再次出现欠单，印证“首次持续清欠”不能理解为永久恢复。观测终点后所需时间和任一管线的单独因果效果仍未知。

## 复验命令与输出

下列命令可在冻结目录重放。比较文件放在评审临时目录。

```sh
cd /workspace/intake-deda/snapshots/P04/54feda50fd60/pipeline-frontier--deda--p04
mkdir -p /tmp/deda-review-science
python -B - <<'PY'
import csv,gzip
from statistics import mean
R=list(csv.DictReader(gzip.open('evidence/recovery-traces.csv.gz','rt')))
C={(r['policy'],int(r['seed'])):r for r in csv.DictReader(open('evidence/recovery-cases.csv'))}
for m in ('mean','seasonal','corrected'):
    events=[]; waits=[]; relapses=0
    for seed in range(24):
        a=[r for r in R if (r['policy'],int(r['seed']))==(m,seed)]
        assert [int(r['t']) for r in a]==list(range(72,120))
        b=[int(r['backlog']) for r in a]
        event=next((i for i in range(12,49) if sum(b[i-12:i])==0),None)
        mapped=C[m,seed]
        assert int(mapped['observed_periods'])==(event or 48)
        assert int(mapped['event'])==int(event is not None)
        assert mapped['confirmation_t']==(str(71+event) if event else '')
        waits.append(event or 48)
        if event: events.append(event);relapses+=any(b[event:])
    print(m,len(events),24-len(events),sorted(events)[11] if len(events)>=12 else '-',mean(waits),relapses)
print(len(R),len(C))
PY
python -B check.py
```

实际退出码为 0。原始输出如下。

```text
mean 0 24 - 48 0
seasonal 24 0 29 31.291666666666668 10
corrected 18 6 38 35.916666666666664 15
3456 72
test_boundary (__main__.Contracts.test_boundary) ... ok
test_exact_integer_targets (__main__.Contracts.test_exact_integer_targets) ... ok
test_frontier_ties (__main__.Contracts.test_frontier_ties) ... ok
test_independent_impulses (__main__.Contracts.test_independent_impulses) ... ok
test_matched_inputs_and_constant_equivalence (__main__.Contracts.test_matched_inputs_and_constant_equivalence) ... ok
test_no_future_information (__main__.Contracts.test_no_future_information) ... ok
test_pipeline_and_service_balance (__main__.Contracts.test_pipeline_and_service_balance) ... ok
test_recovery_censoring (__main__.Contracts.test_recovery_censoring) ... ok

----------------------------------------------------------------------
Ran 8 tests in 0.065s

OK
```
