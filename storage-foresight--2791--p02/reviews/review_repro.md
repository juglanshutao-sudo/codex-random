# P02 · 复现、独立穷举与预报视距反例

独立评审者 `/root/review_repro`，未参加项目实现。冻结代码 `e82bc3226864ac1cb2f0b26387cb754ca4083143`。在 Linux x86_64、CPython 3.12.14 上把冻结树单独复制到临时目录，从副本执行以下命令。判定仅适用于这个提交。

## 从合成来水到逐日结算

执行 `python -B -m unittest discover -s tests -v`、`python -B study.py --sweep --output reviewed`、`python -B audit.py`、`diff -qr evidence/results reviewed` 均退出 0。七项测试通过，三份 CSV 字节一致。24 条合成入流对应 72 次策略重放、1,728 条逐日水账。已公布洪峰的 8 例中滚动策略均比固定储备少弃水、多发电。误报的 8 例中滚动策略均增加缺水。

独立穷举直接按照先供水、再过机、再弃水的规则结算，无复用项目的 outcome 或动态规划。固定种子另造 250 个 1 至 5 天样本，覆盖空库容、零机组、期末目标以及并列最优。动作序列和整数微 MWh 得分全部相同。每例另随机保留一个前缀并把此后所有实际来水加 11，滚动和储备的 500 项前缀比较均一致。

## 可复现的反例

库容 3、初始 2、机组 2、期末目标 2，逐日 (来水,需求,先验) 为 (2,1,0)、(2,2,0)。H=1 时动作为 [2,1]、总分 1.084625。H=2 时动作为 [0,2]、总分 0.889750。第二组在首日按有偏的次日预测留水，延长窗口使整场目标降低 0.194875 MWh 等价。这个反例限制对预见期的外推，保留了预知上界和两项预登记比较结论。

判定：在已定义的有限整数模型中通过复现及额外最优性核验。V3 可在完全相同的实况和预测器上分别改变预见期与窗口末罚，配对报告动作、弃水、供水及得分，再区分收益变化由哪一天引起。

## 独立核验程序

在项目根目录把下列内容存为 `review_probe.py` 后运行 `python -B review_probe.py`。

```python
from itertools import product
from random import Random
from reservoir import Config,Day,replay,summarize

def exhaustive(days,c):
    best=None
    for actions in product(range(c.turbine+1),repeat=len(days)):
        stock=c.initial; score=0
        for action,day in zip(actions,days):
            available=stock+day.inflow
            supply=min(available,day.demand)
            if action>available-supply:
                break
            remain=available-supply-action
            score+=694875*action-3000000*(day.demand-supply)-250000*max(0,remain-c.capacity)
            stock=min(c.capacity,remain)
        else:
            score-=500000*max(0,c.target-stock)
            if best is None or score>best[0]:
                best=(score,actions)
    return best
rng=Random(2791123)
for i in range(250):
    capacity=rng.randrange(5)
    cfg=Config(capacity,rng.randrange(capacity+1),rng.randrange(4),rng.randrange(capacity+1))
    days=[Day(rng.randrange(5),rng.randrange(5),rng.randrange(5)) for _ in range(rng.randint(1,5))]
    bscore,actions=exhaustive(days,cfg)
    best=replay(days,cfg,"oracle")
    assert tuple(r["turbine_units"] for r in best)==actions
    assert round(1e6*summarize(best,cfg)["score_mwh_eq"])==bscore
    cut=rng.randrange(len(days))
    alt=days[:cut+1]+[Day(d.inflow+11,d.demand,d.prior) for d in days[cut+1:]]
    for strategy in ("rolling","reserve"):
        assert replay(alt,cfg,strategy)[:cut+1]==replay(days,cfg,strategy)[:cut+1]
print("250 randomized trajectories: exhaustive optimum, tie order and 500 causal prefix comparisons passed")
cfg=Config(3,2,2,2); days=[Day(2,1,0),Day(2,2,0)]
for h in (1,2):
    rr=replay(days,cfg,"rolling",horizon=h)
    print("horizon",h,"actions",[r["turbine_units"] for r in rr],"score",summarize(rr,cfg)["score_mwh_eq"])

```
