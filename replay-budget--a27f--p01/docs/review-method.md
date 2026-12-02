# 独立复核：检查点预算、基线与样本权重

审查人是批次独立方法审查员 `/root/method`，未参与项目设计或实现。初审对象为 V1 `69ea5c465817064ea822ea21fcb2482d0ef0b95b`。在 Python 3.12.14、Linux 下，核对了协议、规划器、共同动作解释器、穷举参考和注册实验生成器。

**比较的含义。** 静态等距、成本分位点及静态优化均可在初次前向期间免费保存。静态布局可以直接计费：相邻分割点 a、b 之间，第 i 条边参与 b−1−i 次重算。在 36 条 B=2 突发链上独立枚举所有二元切点，36 个最小值均等于运行记录。均匀链的比较有 15/15 个等价结果，n=64、B=2 的动态/静态额外前向为 200/651。另用种子 161 对 n=7,8,9 各抽五组权重（每个位置选自 1、2、11、31），每组检查 B=0 至 3。60 次实际动态运行的前向成本与独立状态图最短路相等。有限检查支持所测输入的结果。

**初审问题。** H2 的 36 个配对种子只产生 30 套不同权重；相同长度和突发位置对应完全相同的实际问题。全批按种子等权的中位数为 40.7407%，每个不同配置等权为 51.4744%。两者均高于 15%。另用 `engine.step` 包装器分别累计普通和求导调用中的权重。`[1,4,1,9]`、B=1、nested 的 17 个普通前向微步由 15 个首次前向和 2 个重算组成，求导另用 15 个微步。总核执行次数不能以“重算 2”表示。已向负责人提出同时公开样本重复和指标分母。

可从项目目录重复数值核与样本核验：

```sh
python -B verify.py
python -B experiment.py > /tmp/a27f-method-p01.csv
cmp /tmp/a27f-method-p01.csv evidence/trials.csv
python -B summarize.py evidence/trials.csv
python -B replay.py --weights 1,4,1,9 --slots 1 --method nested --json
```

```python
from itertools import combinations
from csv import DictReader

for row in DictReader(open("evidence/trials.csv", newline="")):
    if tuple(row[k] for k in ("profile","slots","estimate","method")) != ("burst","2","actual","static"):
        continue
    n, start = int(row["n"]), int(row["burst_start"])
    w = [20 if start <= i < start + n//8 else 1 for i in range(n)]
    seg = {(a,b): sum(w[i]*(b-1-i) for i in range(a,b))
           for a in range(n) for b in range(a+1,n+1)}
    best = min(seg[0,a] + seg[a,b] + seg[b,n] for a,b in combinations(range(1,n), 2))
    assert best == int(row["actual_replay"])
```

**修改后复查。** 重生成的 1242 行数据与登记文件逐字节相同。`verify.py` 报告 2220 次执行核验、370 组小链最短路与静态穷举，以及 231 个均匀链公式对照。修订后的 `summarize.py`（SHA-256 前 16 位 `bfd77f944346513a`）生成的汇总与 `evidence/summary.txt`（`1f27f9fbf23394c0`）逐字节相同。README 已给出 10、9、11 个不同轨迹、两种加权中位数和首次前向/重算/局部导数三个计数。上述问题已关闭。复核范围涵盖所列模型、数据及其额外前向计数；时间、快照读写代价和任意图上的调度最优性均需要其他证据。
