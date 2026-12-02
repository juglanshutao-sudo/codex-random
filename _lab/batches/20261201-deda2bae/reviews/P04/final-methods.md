# P04 独立方法终审

2026-12-01 UTC。任务 `/root/science_methods`，独立研究评审乙，未参加项目实现。V3 冻结提交 `54feda50fd6062c8706c337e0859d36c693d90c4`，仓库树 `eab216f155c5cfefe186c0417c10a13839ef10b1`。快照 diff.patch 的 SHA-256 为 `8f1692f7c031359d718fd17990e9abfc75b1adfcddbadadb0f19102d1a80b533`。运行环境为 Python 3.12.14。

通过，关闭 P04-M1。三种策略在 V1 触发差异的大整数恒定需求上，都精确获得 27021597764222979 与 54043195528445958 两项目标。360 个普通值分数目标和未来需求干预检查也通过。策略目标使用整数算术，经营成本及统计展示仍为浮点。

用全部 3,456 行翻相后轨迹，不调用项目窗口算法，逐个种子枚举 37 个可用起点，检查 72 个政策/种子的事件、删失和绝对确认时刻；独立对经验生存曲线从 0 至 47 的取值求和，核对受限平均等待。均值策略确认 0/24，同季策略 24/24，修正策略 18/24。单独构造两个长度 11 的零欠单序列被欠单打断，以及最后一期才足 12 个连续零的轨迹，分别如期删失和在历时 48 确认。结论仅描述固定提前期、每级缓冲 4、冲击后 48 期内完成首次整季清欠，不能识别个别运输段的因果效应或末期之后的恢复时间。

## 从 V1 重放原挑战

在上述提交的项目目录运行 [V1 方法评审](methods.md) 中第一段完整 shell 命令。执行本次复验时使用的等价命令及实际输出如下。

```sh
PYTHONPATH=. python -B /tmp/deda-methods/P04.py
```

```text
360 exact target and future-intervention checks passed
mean expected (27021597764222979, 54043195528445958) observed (27021597764222979, 54043195528445958)
seasonal expected (27021597764222979, 54043195528445958) observed (27021597764222979, 54043195528445958)
corrected expected (27021597764222979, 54043195528445958) observed (27021597764222979, 54043195528445958)
```

## V3 独立样例

同样在项目目录执行，完整命令、输入及观察如下。

```sh
PYTHONPATH=. python -B - <<'PY'
import csv,gzip,json
from statistics import mean
from collections import defaultdict
from recovery import first_clear_window
cases=list(csv.DictReader(open('evidence/recovery-cases.csv')))
with gzip.open('evidence/recovery-traces.csv.gz','rt') as f: rows=list(csv.DictReader(f))
summary=json.load(open('evidence/recovery.json'))
groups=defaultdict(list)
for r in rows:groups[r['seed'],r['policy']].append(r)
for c in cases:
    series=sorted(groups[c['seed'],c['policy']],key=lambda r:int(r['t']))
    assert [int(r['t']) for r in series]==list(range(72,120))
    hits=[i+12 for i in range(37) if all(int(r['backlog'])==0 for r in series[i:i+12])]
    assert int(c['event'])==bool(hits)
    assert int(c['observed_periods'])==(hits[0] if hits else 48)
    assert c['confirmation_t']==(str(71+hits[0]) if hits else '')
for policy, values in summary.items():
    cases_p=[c for c in cases if c['policy']==policy]
    events=[int(c['observed_periods']) for c in cases_p if int(c['event'])]
    survivor=[1-sum(x<=t for x in events)/24 for t in range(48)]
    assert abs(sum(survivor)-values['restricted_mean_wait_48'])<1e-12
    assert values['median_confirmation']==next((t for t in range(1,49) if sum(x<=t for x in events)>=12),None)
    print(policy,len(events),values['median_confirmation'],values['restricted_mean_wait_48'])
assert first_clear_window([0]*11+[1]+[0]*11) is None
assert first_clear_window([1]*36+[0]*12)==48
print('72 case windows and three empirical survival curves agree')
PY
```

```text
mean 0 None 48
seasonal 24 29 31.291666666666668
corrected 18 38 35.916666666666664
72 case windows and three empirical survival curves agree
```
