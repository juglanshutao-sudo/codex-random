# 独立复现与反例审查 · P03 审 P04

评审者为本批次 P03 负责人，未参与 P04 项目开发。被审 V1 为 f7b8fb1，CPython 3.12.14。以下结论针对该版本和 PREREG 中的合成模型。

在项目目录运行 `python3 -B study.py /tmp/lift-pr03-rerun`、`diff -r results /tmp/lift-pr03-rerun`，全部实验结果逐字节相同。四个已有单元测试通过。census.json 的 SHA-256 为 e7e63086bc6868da88c402e94e4077cf896b28dfa76b9a211c946e44db7dc4fb，samples.csv 为 fa725633ea93d1f518fb244229e919cfd3804bd68b0b2efab45f44bf3fc56a13。

独立 oracle 仅用已发布输入，不导入作者的模块。它维护待办请求 ID 集、冻结的到达时刻上限，按磁道坐标逐一探查两个朝向。对 864 个实验逐项比较 seek、max_wait、finish、tagged_wait 全部相同。另枚举 1,548 个轨迹，冻结方法的最大等待下降 132、相等 1,367、升高 49，复现了双方向的反例。拥挤情形下某个远端请求得到保护并不保证系统最长等待下降。原 README 对 H2 的否定判定符合 24 对的预设阈值。本职责范围通过，未发现需要阻断交付的问题。

下方是本次实际执行的独立核查脚本，从本项目目录用 Python 执行。

```python
from collections import defaultdict, Counter
from itertools import combinations_with_replacement, product
import csv,json
from pathlib import Path

def oracle(trace, policy, transfer=2):
    pending = set(range(len(trace)))
    t,pos,direct,cutoff = 0,32,1,-1
    total = worst = 0
    waits = {}
    while pending:
        t=max(t,min(trace[i][0] for i in pending))
        ready = sorted((trace[i][0],i,trace[i][1]) for i in pending if trace[i][0]<=t)
        if policy == 'frozen':
            if ready[0][0]>cutoff:
                cutoff = t
            ready = [v for v in ready if v[0]<=cutoff]
        if policy == 'fcfs':
            arrival,i,target=ready[0]
        else:
            # Sweep track coordinates in order. A sweep may touch the end here
            # for lookup only; actual distance is charged to the chosen track.
            first=range(pos,64 if direct>0 else -1,direct)
            back=range(pos,-1 if direct>0 else 64,-direct)
            for target in (*first,*back):
                eligible=[v for v in ready if v[2]==target]
                if eligible:
                    arrival,i,_=eligible[0]
                    break
            if target!=pos:
                direct = 1 if target>pos else -1
        waits[i]=t-arrival
        worst=max(worst, waits[i])
        total+=abs(target-pos)
        t+=abs(target-pos)+transfer
        pos=target
        pending.remove(i)
    return total,worst,t,waits

def main():
    traces = defaultdict(list)
    with open('results/inputs.csv') as f:
        for row in csv.DictReader(f):
            profile=traces[(row['kind'],row['seed'])]
            assert int(row['id'])==len(profile)
            profile.append((int(row['arrival']),int(row['track'])))
    counts=0
    with open('results/samples.csv') as f:
        for row in csv.DictReader(f):
            seek,worst,t,waits=oracle(traces[row['kind'],row['seed']],row['policy'],int(row['transfer']))
            assert (seek,worst,t)==tuple(int(row[k]) for k in ('seek','max_wait','finish'))
            assert row['tagged_wait']==(str(waits[1]) if row['kind']=='hot' else '')
            counts+=1
    assert counts==864
    print(counts,'sample rows match on all fields')
    small=Counter()
    for n in range(1,5):
        for times in combinations_with_replacement((0,1,4),n):
            for tracks in product((31,32,33),repeat=n):
                trace=list(zip(times,tracks))
                diff=oracle(trace,'frozen')[1]-oracle(trace,'look')[1]
                small['equal' if diff==0 else 'frozen_lower' if diff<0 else 'frozen_higher']+=1
    assert dict(small)==json.loads(Path('results/census.json').read_text())['counts']
    print(dict(small))
main()
 ```

## V3 复验

重新运行 horizon.py，evidence/depth 的两张表逐字节相同。独立逐轨 oracle 用已发布前缀在 512 行上进一步验证两种策略的最坏等待、远端等待及差值。另构造后续间隔为二十个 3 接上 2 与 j（j=1,2,3）的三个热点流，令 d=3，最后到达时刻分别为 63、64、65，独立 oracle 得到差值 +1、0、−1，核对了 64 边界的三个方向。README 解析式假设后续间隔至多 d 且至少两个后续请求，在这些条件下与不可抢占服务时钟吻合。V3 本职责通过。
