# 问题与文献独立评审

评审任务为 `/root/p02`，未参与 P01 的设计、排序器以外的研究代码或实验实现。被审版本为 `69ea5c4`，在 Linux CPython 3.12.14 中对照核实该版本的 docs/protocol.md、engine.py、experiment.py 和 evidence/trials.csv 与审查时的工作副本相同。范围是问题、来源、算法适用边界与合成样本选择。

## 参照与边界

- dolfin-adjoint“Properties of the adjoint equations”末节以步数是否预知区分离线和在线检查点。实验知道步数，预测代价与实际代价可以发生偏差。两项假设彼此独立。[文档](https://www.dolfin-adjoint.org/en/stable/documentation/maths/4-adjoint.html)
- Siskind 与 Pearlmutter 的摘要将分治检查点施加到嵌套执行区间，通过暂停和恢复获取不同区间。该项目限定链的时间步为动作粒度，所测嵌套策略的说明符合这个限制。[论文](https://arxiv.org/abs/1708.06799)
- Beaumont 等人的摘要区分存层输入和存整个求导历史。第 4 节讨论激活大小异质时持久性失效。本项目故意固定状态大小，改变前向计算量；输入模型和比较单位明确，不能将其结果直接换算为真实神经网络训练提速。[论文](https://arxiv.org/pdf/1911.13214)

模型把常驻初值与一个活动状态放在 B 个额外快照槽之外。engine.execute 中每次 visit 时的局部导数含一次前向重放，未计入 replay。所有日程都调用相同的局部导数，扣除此公共项是合适的。均匀链静态最优性也可直接核实：长度 l 的区间耗费 l(l−1)/2，长度差至少 2 时，从长区间向短区间移一步能降低合计成本。因此等长或相差一的分段最优。非均匀和动态调度的结论需保留各自的策略族与模型限制。

## 独立计算与问题 Q1

使用以下程序独立枚举双槽的全部静态位置，并为所有合法突发位置检查最小成本，无需调用项目的规划器。原始 CSV 中的 36 个静态结果均等于独立枚举的最优结果。以种子为单位得到的成对降幅中位数为 40.7407407%。按位置方差和重复的影响只按描述统计解读。

```python
import csv
from itertools import combinations
from statistics import median

with open("evidence/trials.csv") as source:
    rows = list(csv.DictReader(source))
sample, population = [], []
for n in (24, 48, 64):
    index = {}
    for start in range(n - n//8 + 1):
        w = [20 if start <= i < start + n//8 else 1 for i in range(n)]
        seg = {(a,b): sum((b-1-i)*w[i] for i in range(a,b))
               for a in range(n) for b in range(a+1,n+1)}
        def cost(a,b):
            return seg[0,a] + seg[a,b] + seg[b,n]
        base = cost(n//3, 2*n//3)
        best = min(cost(a,b) for a,b in combinations(range(1,n), 2))
        index[start] = best, 100*(base-best)/base
    profile = [r for r in rows if r["profile"]=="burst" and int(r["n"])==n
               and r["slots"]=="2" and r["estimate"]=="actual" and r["method"]=="static"]
    for row in profile:
        best, reduction = index[int(row["burst_start"])]
        assert int(row["actual_replay"]) == best
        sample.append(reduction)
    print(n, len(index), len({r["burst_start"] for r in profile}),
          [(s,b) for s,(b,gain) in index.items() if gain == 0])
    population.extend(gain for _,gain in index.values())
print(median(sample), median(population))
```

| 长度 | 全部可能位置 | 实际取到的不同位置 | 静态与周期代价相等的位置及代价 |
| ---: | ---: | ---: | --- |
| 24 | 22 | 10 | 起点 5，微步数 141 |
| 48 | 43 | 9 | 起点 10，微步数 645 |
| 64 | 57 | 11 | 起点 13，微步数 1183 |

全部 122 个长度和位置组合以位置计一次时，中位降幅为 45.6979007%。这个额外实验的权重与预定假设的种子加权不同。Q1 指向首页的解释边界：实测样本最低降幅为 1.24%，但模型允许 0% 改善，并且 36 个种子条件只对应 30 个不同输入。已将可复验的等值例和输入数报告给负责人，请补充读者可见的说明。其余审查范围内支持实验设问和窄范围结论；未在本项评审中验证所有动态优化器实现。

**Q1 复验关闭。** 负责人在 README 的研究结果中列出了各长度的不同轨迹数，并举出三个等值位置及其绝对代价。我重新读取更新处并从 trials.csv 以 (n, burst_start) 去重计算，得到 30 条轨迹、中位降幅 51.4744391%，与补入表述一致。保留 36 条预注册样本的原始主判据。问题、文献和解释范围审查通过。
