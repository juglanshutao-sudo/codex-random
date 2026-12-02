# P02 · 分层果园 · V1 独立复现与反例

评审任务为核验分层抽样和独立抽样在等预算下的有限样本方差比较。评审人 `/root/audit_replication`，2026-12-01 UTC。冻结提交 `f9142397d50566ee7708dea6f087d35ad68181d0`，路径 `strata-orchard--68f0cdf3--p02`。环境为 Linux、CPython 3.12.14。所有命令从冻结项目目录执行，`study.py run` 需要一个尚不存在的目的目录。

## 重建与原始行核验

```sh
python3 -B -m unittest -q
python3 -B study.py run /tmp/reva68_p02
diff -qr evidence/main /tmp/reva68_p02
python3 -B study.py replay --d 2 --n 4 --share 1 --replicate 0 | cmp - evidence/replay-d2-n4-s100-r0.csv
```

8 项测试通过。18 个原始 CSV、summary、manifest 和单次点回放逐字节一致。我从每个条件的原始估值重算样本方差比，核对编号恰为 0–1,023、两种方法每次都评估 n 个点，18,432 对记录全部通过。下表为独立重算的点估计及全量重跑重现的 95% 配对区间。

| d | n | 交互份额 | LHS/IID | 区间 |
|---:|---:|---:|---:|---:|
| 2 | 16 | 0 | 0.004149 | 0.003662–0.004701 |
| 8 | 16 | 0 | 0.003992 | 0.003519–0.004465 |
| 2 | 4 | 1 | 1.341421 | 1.213351–1.497825 |
| 8 | 4 | 1 | 1.279633 | 1.139524–1.447027 |
| 2 | 64 | 1 | 1.115473 | 0.980841–1.271443 |
| 8 | 64 | 1 | 1.034568 | 0.912684–1.180403 |

两项预设判据在面板内通过。n=64 两个区间都跨 1。随着 n 增加，给定 1,024 次重复的判别力不足以由该区间确定小幅损失的方向。

## 解析边界与独立抽样

二维 n=4 时，线性加权解析比为 (1−s)/16 + s·331/256。与 1 相等的交互方差份额为 16/21≈0.76190。在阈值两侧，我另写了抽样器，固定单独主种子 723119，为每种抽样方法独立生成 16,384 个四点设计。s=0.70 时实测比 0.926681，解析值 0.923828。s=0.85 时实测比 1.113326，解析值 1.108398。前一例具有很高的交互份额，LHS 仍改善方差。后一例越过阈值才出现损失。

若读者把“含交互”理解为必然增加估计误差，会错过阈值两侧的不同结果。该阈值依赖独立均匀坐标、规定的 A/B 模型和预算。未验证任意高维函数、优化 LHS、单次绝对误差或每个种子。可在正文保留解析临界点作为复验边界。若生成器、随机种子方案或重抽逻辑更改，应先满足上述原始行的等预算断言，再重建全量表格。独立模拟的数值仅绑定这里给出的实现和种子。

## 可执行的独立审查

将以下代码保存为 `/tmp/review-p02.py`，从项目目录执行 `python3 -B /tmp/review-p02.py`。

```python
import csv, random
from pathlib import Path
from math import sqrt, fsum
from statistics import variance
summary = list(csv.DictReader(open('evidence/main/summary.csv')))
for row in summary:
    d,n,s=int(row['d']),int(row['n']),float(row['share'])
    path=Path('evidence/main/raw')/f'd{d}-n{n}-s{int(100*s):03}.csv'
    raw=list(csv.DictReader(path.open()))
    assert [int(z['replicate']) for z in raw]==list(range(1024))
    assert all(int(z['iid_calls'])==int(z['lhs_calls'])==n for z in raw)
    a,b=([float(z[m+'_est']) for z in raw] for m in ('iid','lhs'))
    ratio=variance(b)/variance(a)
    assert abs(ratio-float(row['ratio']))<1e-12
    if (n,s) in [(16,0),(4,1),(64,1)]:
        print(d,n,s,*(round(float(row[k]),6) for k in ('ratio','ci_low','ci_high')))
# New independent design: common points across mixture shares, different designs across methods.
rng=random.Random(723119)
def estimates(n, lhs):
    cols=[]
    for dim in range(2):
        bins=list(range(n))
        if lhs: rng.shuffle(bins)
        cols.append([sqrt(12)*(((k+rng.random())/n if lhs else rng.random())-.5) for k in bins])
    return (fsum(x+y for x,y in zip(*cols))/(n*sqrt(2)),fsum(x*y for x,y in zip(*cols))/n)
draws=[[estimates(4,lhs) for _ in range(16384)] for lhs in (False,True)]
for share in (.7,.85):
    vi,vl=(variance(sqrt(1-share)*a+sqrt(share)*b for a,b in draw) for draw in draws)
    expected=(1-share)/16+share*(1+(15/16)**2/3)
    print(share,round(vl/vi,6),round(expected,6))
```
