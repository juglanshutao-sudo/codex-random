# P01 · 独立复现与反例评审

**结论：通过。** 提交 391977fa5d3fedee7d2049ae9621a4c9a2eb8aee；CPython 3.12.14，Linux。独立实验使用归档中的源文件、空白输出目录和新进程，另读同一提交的事前研究计划。复现人承担对照与反例复核，未改动产品。

```bash
tmp=$(mktemp -d)
git -C /workspace/lab archive 391977fa clock-corridor--a83f6b--p01 | tar -xf - -C "$tmp"
cd "$tmp/clock-corridor--a83f6b--p01"
export PYTHONDONTWRITEBYTECODE=1
python -B -m unittest -v
python -B experiment.py run ../run
python -B witness.py > ../witness.json
python -B experiment.py inspect examples/two-worlds.csv
python -B experiment.py inspect examples/offset-step.csv
for f in trials.csv summary.csv decision.json; do cmp "evidence/$f" "../run/$f"; done
cmp evidence/v0-witness.json ../witness.json
```

$tmp 是已创建的空临时目录。7 项测试通过，3,072 行逐种子结果、36 行指标、决策 JSON 和 V0 双世界见证都逐字节一致。逐种子 CSV 的 SHA-256 为 `d95a832c1350f2f02a655a964be86e82db79378ea3a3aed36336c84149654fb2`。主检验比值 0.4784283513，95% 区间 [0.3887343533, 0.5908385093]。所有覆盖、样本前缀宽度、单探测等价和底值失败数均为 0。双世界区间为 [−4,1]；跳变样例以 2 退出并指出下界 18,000 µs 超过上界 2,000 µs。

我从种子的均匀随机数和逆分布直接重建了前反向延时，再由单向最小延时与最小总延时计算统计量。三种估计与上下界在全部 3,072 个前缀上一致。Q32 三组 p95 分别为 310.5、649、3121.25 µs。

**独立反例。** 真偏移是 +7 µs，第一条探测的双向时延各 30 µs，另 31 条为前向 0、反向 100 µs。绝对起点为 10³⁰，服务端处理 13 µs。可行区间为 [−23,7]，区间中点 −8，最短往返估计 +7，中位数 −43。真实偏移仍在区间，最短往返反而准确。这限定了优越性对队列分布的依赖，符合原文的合成条件。

**处置。** 本版复现没有发现待修缺陷。真实链路的相关排队与漂移没有现场数据可检验，本评审只对上述模拟条件负责。

## 独立计算复核源码

在上文项目临时目录旁将以下代码保存为 independent.py，在项目目录执行 `PYTHONPATH=. OPENBLAS_NUM_THREADS=1 python -B ../independent.py`。先按上述命令生成 ../run。可直接复制同目录的 P01-replication-check.py 作为 independent.py。

```python
import csv, json, math, random, statistics, subprocess
from fractions import Fraction
from pathlib import Path
raw=list(csv.DictReader(open('../run/trials.csv')))
def check(row):
    s=random.Random(int(row['seed']))
    assert int(row['truth'])==s.randint(-50000,50000)
    offset=int(row['truth'])
    n=int(row['probes'])
    ff,rf,mf,mr={'S':(2000,2000,4000,4000),'Q':(2000,2000,8000,2000),'F':(8000,2000,4000,4000)}[row['regime']]
    # Recover quantiles from uniforms independently, without the experiment's stamp/estimate functions.
    pairs=[(ff+round(-math.log(1-s.random())/(1/mf)),rf+round(-math.log(1-s.random())/(1/mr))) for _ in range(n)]
    shortest=min(pairs,key=sum)
    lo=offset-min(r for f,r in pairs); hi=offset+min(f for f,r in pairs)
    expected=(lo,hi,(lo+hi)/2,offset+(shortest[0]-shortest[1])/2,offset+statistics.median((f-r)/2 for f,r in pairs))
    assert expected==tuple(float(row[k]) for k in ['lower','upper','intersection','minimum_rtt','median_midpoint'])
for row in raw: check(row)
q=[r for r in raw if r['regime']=='Q' and r['probes']=='32'];rank=math.ceil(0.95*len(q))-1
print('rows',len(raw),'Q32 independently recovered p95s:',*[sorted(abs(float(r[k])-int(r['truth'])) for r in q)[rank] for k in ['intersection','minimum_rtt','median_midpoint']])
path=Path('../correlated.csv')
# first trace symmetric; all others perfectly anticorrelated, with zero forward and long reverse.
with path.open('w') as out:
    w=csv.writer(out);w.writerow(('t1','t2','t3','t4'))
    for i in range(32):
        t1=10**30+i*1000; t=7; f,r=(30,30) if i==0 else (0,100); d=13
        w.writerow((t1,t1+t+f,t1+t+f+d,t1+f+d+r))
p=subprocess.run(['python','-B','experiment.py','inspect',str(path)],capture_output=True,text=True,check=True)
a=json.loads(p.stdout);print('correlated input',a);assert Fraction(a['intersection'])==-8 and Fraction(a['minimum_rtt'])==7
p=subprocess.run(['python','-B','experiment.py','inspect','examples/offset-step.csv'],capture_output=True,text=True)
assert p.returncode==2;print(p.returncode,p.stderr.strip())
```
