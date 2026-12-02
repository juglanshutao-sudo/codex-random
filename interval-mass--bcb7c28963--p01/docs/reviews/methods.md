# P01 方法与实现独立评审 B

受审快照 `077ff73322f3d7ce7194a30e3a5796d79ad5198f`。截至该快照，本目录涉及 `5b0fd8ee1cd4b0c0848c7813190971ff5cb65fe4`、`f28a89f93367b01e5398cf3ec2f09a278d9bbd05`。使用 `git archive SHA:interval-mass--bcb7c28963--p01` 解包到独立临时目录。Linux x86_64 6.18.64，CPython 3.12.14，NumPy 2.3.5。评审未参与实现。

## 首轮实测

- `python -B interval_mass.py data/overlap.csv --times 1.5 2` 返回 0。默认容差下第一单元质量 0.66666662693，两时刻的 CDF 范围分别为 [0,0.66666662693]、[0.66666662693,0.66666662693]。由两单元覆盖行直接得到似然 p²(1−p)，与计算吻合。
- `python -B validate.py` 五项通过。`python -B accept.py` 核对了 23040 行观测、240 个拟合、6 个组。EM 的上界来自均值对数似然在当前单纯形点的切平面。基线与主方法共享区间，拟合函数只收 (L,R)。生成器仅在信息性访视压力组用真值选择访视相位，打分时才使用真 CDF。未见真值进入拟合。包络是在给定拟合质量下重分配单元内位置所得，不带抽样覆盖率解释。
- 研究对象为固定 12 天窗口内所有已观测失效的两个合成分布。生成器强制的巡检边界、抽样与数值积分均限定结论。

## B1 日历比较同时改变了完整预定巡检次数

`experiment.py:31` 的相位 0 生成 [0,3,6,9,12]，相位 0.75 生成 [0,0.75,3.75,6.75,9.75,12]。在每个寿命分布的 40×96 个设备上，独立错峰的完整预定日历平均 5.741927 次，同步 5 次。它们不是观测到失效之前实际完成的巡检次数。H1 的原始日历间比较成立，无法从原始差直接分解相位、区间边缘及排定巡检预算的作用。

为检验影响，对同种子和同寿命使用一项自行定义的辅助日历。项目目录中运行以下代码。

```python
from bisect import bisect_left
from statistics import fmean
from experiment import LAWS, REPEATS, simulate, measure
for law in LAWS:
    runs = []
    for rep in range(REPEATS):
        rows = []
        for _, t, phases in simulate(rep, law):
            p = phases[1]
            visits = [0,3+p,6+p,9+p,12]
            j = bisect_left(visits,t)
            rows.append((visits[j-1],visits[j]))
        runs.append(measure(rows, law))
    print(law, [fmean(x[key] for x in runs) for key in ("width","difference")])
```

递增输出 0.07213518、+0.00139789，递减输出 0.14453650、−0.01793493。两组都比同步的 0.25 窄。原始错峰的递减组为 0.06255、+0.00275，改变端部日历并固定次数后，点估计优劣方向可反转。该辅助比较刻意改变了首次内部巡检的时刻，不能单独归因于次数。责任人 P01。建议在主要解释中写明两套日历的预算差，可报告一项等预算敏感性并标成事后。原版复验状态为已重现，待改版核对。

## B2 相邻浮点端点使中点 ECDF 在左端提前跳变

外部 CSV 只需两行。第一行为 `L,R`，第二行为 `1,1.0000000000000002`。运行 `python -B interval_mass.py case.csv --times 1`，实得 `lower=uniform=upper=0, midpoint_ecdf=1.0`。数学中点严格大于 1。原因在 `interval_mass.py:90`，浮点中点舍入回左端。登记数据不触及该反例。责任人 P01。建议对外部时点以两侧距离比较并明确开左端约束，新增相邻浮点数的回归。原版复验状态为已重现，待改版核对。
