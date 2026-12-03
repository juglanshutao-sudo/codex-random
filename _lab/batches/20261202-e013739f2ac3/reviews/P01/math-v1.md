# 迟报分流台 · 问题、文献与方法独立评审

评审者 `/root/review_math`，由 `/root` 派单，未参与该项目设计、实现或实验。批次 `20261202-e013739f2ac3`，P01，V1 提交 `44f0d69c7773654d524a9770a9d728245c9372c5`。本次只读取冻结目录。

方案文件的 SHA-256 为 `2989feb2e22c25f003aa73882e5fa80efd7cc9af1488884a96d085d43744872a`，与所存校验文件一致。我查阅了 Git 父提交，该项目的方案、结果同时首次进入 V1 提交。哈希能证实内容对应，独立可查的 Git 历史尚不能证明落盘与运行的先后。上述先后由作者的阶段记录说明。

等待差验证了有限窗口内策略优劣。直接先例已经提出周期公共信息、扎堆和随机候选，用现有代码能够检验八台小系统里是否实际出现了这条机制。原论文的实时二选采样有放回，本文取随机优先序的前两台，给定订单的服务需求和平局优先序在各策略间共享，适合配对。文献中的极限及稳态远离本项目的有限时窗。[Mitzenmacher 的旧信息模型](https://www.eecs.harvard.edu/~michaelm/NEWWORK/postscripts/oldinfo-conf.pdf) · [二选模型第 1 节](https://www.eecs.harvard.edu/~michaelm/postscripts/tpds2001.pdf)

**要求修改 M1。** 正文用启动初期的代表订单解释扎堆。这样的对照涉及三个不同历史系统，也未给出一个周期里连续派往同台的频率。为使机制与等待指标能够分别核验，本人按预定的 20 个输入种子，在 ρ=0.85 的测量窗口，给所有策略套上相同的长度 4 时间格，统计同格内前后相邻两单选中同台的次数与有效对数。分别按每次复制算比例后取均值。该诊断为事后提出。逾越时间格的订单对与前 800 笔都不计。它检验扎堆的伴随现象，因果中介尚未识别。

| 观察周期 | 全选 | 二选 | 随机 |
| --- | ---: | ---: | ---: |
| 0 | 0.079848 | 0.107103 | 0.124826 |
| 4 | 0.625088 | 0.174246 | 0.124826 |

Δ=4 的全选区间为 [0.609600, 0.640576]，二选为 [0.171784, 0.176709]。随机策略理论值 1/8。同期三个平均等待分别为 7.122493、2.563323、5.527262。README 顶部及表格的 7.123 经二次取整，原始均值保留三位小数为 7.122。

**验收。** 给出可重跑的事后机制度量、每种子分子分母、共同计入的时间格及聚合规则。从这些数据回建均值，并确认随机策略跨周期的计数相同、与 1/8 相容。可选用另一种预先说清的集中度指标。修正 7.122 的三位小数显示。H1/H2 的协议门槛和逐种子分析仍成立。

## 复算命令

从上述冻结版本的项目根目录执行。以下为实际运行的评审探针，工作目录替代了临时脚本中的绝对冻结路径。

```bash
OPENBLAS_NUM_THREADS=1 python3 -B - <<'PY'
from pathlib import Path
import csv, io, sys, itertools, statistics as st, math
from collections import Counter
from scipy.stats import t
p = Path.cwd()
sys.path.insert(0, str(p))
from dispatch import workload, simulate
def count(seed, period, policy):
    jobs = workload(seed, 8, .85, 4400)
    f = io.StringIO()
    res = simulate(jobs, 8, period, policy, 800, csv.writer(f))
    f.seek(0)
    rows = list(csv.reader(f))[800:]
    # Pair adjacent arrivals in original time order; compare unchanged bulletin age bins.
    pairs = [(a,b) for a,b in zip(rows,rows[1:]) if math.floor(float(a[2])/4)==math.floor(float(b[2])/4)]
    return sum(a[8]==b[8] for a,b in pairs) / len(pairs), res['mean_wait']
for period in [0,4]:
    for pol in ['global','two','random']:
        vals=[count(seed,period,pol) for seed in range(8100,8120)]
        a,b=map(list,zip(*vals))
        margin=t.ppf(.975,19)*st.stdev(a)/(20**.5)
        print(period,pol,'collision',round(st.mean(a),6),'ci',tuple(round(x,6) for x in(st.mean(a)-margin,st.mean(a)+margin)),'wait',round(st.mean(b),6))
PY
```
