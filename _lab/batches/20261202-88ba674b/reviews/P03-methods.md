# P03 方法与实现评审 · 重叠硬币串的胜率

批次 20261202-88ba674b，模式 create_batch，独立方法与实现评审 /root/methods，回报 /root。审查提交 `3a23ee383656b5a26dfe105e35e30f78c0570f1e`。在仓库根执行 `git diff --exit-code 3a23ee3 -- *88ba674b--p0[1-4]` 返回 0，复制四个项目到独立临时目录复验。以下命令均在对应项目副本目录运行。

**初审判定：全数截尾时 Wilson 包络端点需修。最终复验达标，见文末 77296ca 签核。**

## 研究问题与核验

求解器在同一串投掷上保留能构成目标真前缀的最长后缀，两个目标共享同一个停止时刻。单串等待时间来自两个单目标方程，均以空前缀开始。仿真独立用滚动尾串和精确有理数整数抽样；变更每局起始状态、分流给两方或者省略截尾局都会改变研究量，源码未见这类混用。

独立采用偏币加权前后缀重叠公式。C(X,Y) 对所有 X 后缀与 Y 前缀吻合的正长度 k 累加 1/P(Y 前 k 位)。两条恒等式为 Eτ = w C(A,A)+(1−w) C(B,A) 和 Eτ = w C(A,B)+(1−w) C(B,B)，由此求 w 与 Eτ。单串均值为自身重叠数。探针逐行检查了 168 个有序配对的 4 个精确数以及五类基线判定，均严格有理相等。另取长度 2、4、5，每个串与其 H/T 逐位互换串竞赛，在 p=1/37、9/10 下的 104 组与求解器也全部相等。打开三份 gzip 核对连续局号、步数均值和胜场；每份均为 20000 局，THH 分别获胜 19216、17463、14065 次，未决均为零。

## 需修与验收

`python -B race.py THT HTT --heads 1/3 --cap 2 --simulate 25` 必定产生 25 个未决（两个目标长度均为 3）。CLI 返回 `empirical_win_bounds=[0.0,1.0]`，`wilson95_envelope=[1.3877787807814457e-17,0.9999999999999999]`。由于每局截尾，保守包络的两侧应精确等于 0、1。用浮点加减得出的下上界严格排除了端点，误差约一个浮点单位。修复 `wilson` 的零次/满次边界，以本例严格断言 `[0.0,1.0]`，复跑现有三个偏度以证实原始仿真胜数与区间无回归。对主研究的非端点经验胜率无影响。

上述偏币公式也可纳入项目验证，以独立于高斯消元的方式系统检查偏币的共同终局均值。本次没有穷举长度 4 和 5 的所有偏币有序配对。

## 独立探针复现命令

在本项目目录执行下列命令。脚本的实际运行方式为 `PYTHONPATH=. python -B /tmp/methods-88ba/m3.py`，此处内联相同内容，便于换机器运行。

```sh
PYTHONPATH=. python -B - <<'PY'
from fractions import Fraction as Q
from pathlib import Path
from itertools import product
from collections import Counter
from math import prod
import csv, gzip,json
from race import analyze

def cross(x,y,p):
    return sum(1/prod(p if ch=='H' else 1-p for ch in y[:i])
               for i in range(1,len(y)+1) if x[-i:]==y[:i])
def check(a,b,p,row):
    aa,ab,ba,bb=[cross(x,y,p) for x,y in [(a,a),(a,b),(b,a),(b,b)]]
    w=(bb-ba)/(aa-ab+bb-ba)
    t=w*aa+(1-w)*ba
    assert [Q(row[k]) for k in ('win_A','wait_A_alone','wait_B_alone','mean_race_tosses')]==[w,aa,bb,t]
    signs=((bb>aa)-(bb<aa),(w>Q(1,2))-(w<Q(1,2)))
    expected=('both_tied' if signs==(0,0) else 'waiting_tied' if not signs[0] else
              'race_tied' if not signs[1] else 'correct' if signs[0]==signs[1] else 'reversed')
    assert row['baseline']==expected

rows=list(csv.DictReader(open('data/pairs.csv')))
for r in rows: check(r['A'],r['B'],Q(r['p_H']),r)
extra=0
for length in (2,4,5):
    words=[''.join(v) for v in product('HT',repeat=length)]
    for i,a in enumerate(words):
        b=words[-1-i]
        for p in (Q(1,37),Q(9,10)):
            check(a,b,p,analyze(a,b,p))
            extra+=1
summary=json.load(open('data/summary.json'))
for p,v in summary.items():
    with gzip.open('data/trials-'+p.replace('/','-')+'.csv.gz','rt') as fp:
        ts=list(csv.DictReader(fp))
    assert [int(r['trial']) for r in ts]==list(range(1,20001))
    tally=Counter(r['winner_or_open'] for r in ts)
    assert tally=={'THH':v['A_wins'],'HHH':v['B_wins']}
    assert sum(int(r['tosses']) for r in ts)/20000==v['mean_capped_tosses']
    print(p,sorted(tally.items()))
print('preregistered',len(rows),'extra',extra)
PY
```


## 6994429 修正与扩展复验 · 达标

对提交 `699442958e831f323f20ce2962b9b2a756745a98` 的项目运行 `git diff --exit-code 6994429 -- pattern-race-odds--88ba674b--p03` 返回 0，另复制至临时目录。原失败命令 `python -B race.py THT HTT --heads 1/3 --cap 2 --simulate 25` 现在给出 25 个未决，两个区间都精确等于 [0.0,1.0]。验证 1001 个样本量（1–999、4000、20000）的零胜下界及全胜上界全部正确。重跑上文独立加权重叠探针，168 个主条件、104 个扩展比较、60000 局原始数据仍全部通过；`python -B -m unittest -q` 8 项全通过。

新增有限时窗的独立探针保留每条路径最终 L−1 个原始字符，用整数加权计数。每步直接对整段文字和两个目标比对；仅在读出结果时将剩余后缀折叠至目标前缀。因此可以逐项核对两方已胜、未决、截断停时均值、截止后 A 胜率和未决前缀质量。截止后 A 胜率还用独立偏币重叠公式计算无限时胜率减去截止前胜率。

- THT/HTT、p=1/3、截止 2 的两方已胜均为 0，未决与均值为 1 和 2；4 个未决前缀质量及之后的 A 胜率 7/12 全部吻合。
- HHTT/HTHH、p=1/2、截止 12 的两方已胜及未决为 663/2048、53/128、537/2048，截断均值 4269/512。每个输出均与归档严格相等。
- 对长度 2–5 的四个样例，在截止为 0、1、2、5、11、51、250 时各核查一次，共 28 组，包含 p=31/32，所有精确概率和前缀质量一致。`python -B race.py HH TT --horizon 251` 返回 2，明确提示 0–250 的范围。

复验覆盖这两份已发布样例和列出的偏度、长度、截尾范围。独立探针执行命令如下。

```sh
PYTHONPATH=. python -B - <<'PY'
from collections import Counter
from fractions import Fraction as Q
from pathlib import Path
from itertools import product
from math import prod
from json import loads
from race import finite_horizon,analyze,wilson

def oracle(a,b,p,t):
    # Record every literal suffix of length <= L-1. Counts are integer numerators.
    active=Counter({'':1});wins=Counter();steps=0
    den=p.denominator
    for n in range(t):
        steps=steps*den+sum(active.values())*den
        wins=Counter({w:c*den for w,c in wins.items()})
        next_active=Counter()
        for tail,count in active.items():
            for letter,weight in (('H',p.numerator),('T',den-p.numerator)):
                word=tail+letter
                if word in (a,b): wins[word]+=count*weight
                else: next_active[word[-(len(a)-1):]]+=count*weight
        active=next_active
    W=den**t
    prefixes={w[:j] for w in [a,b] for j in range(len(a))}
    by_prefix=Counter()
    for tail,count in active.items():
        s=max((q for q in prefixes if tail.endswith(q)),key=len)
        by_prefix[s]+=Q(count,W)
    def cross(x,y):
        return sum(1/prod(p if l=='H' else 1-p for l in y[:i]) for i in range(1,len(y)+1) if x[-i:]==y[:i])
    v=cross(b,b)-cross(b,a)
    win=v/(v+cross(a,a)-cross(a,b))
    return dict(A_by_limit=Q(wins[a],W),B_by_limit=Q(wins[b],W),still_open=Q(sum(active.values()),W),
                mean_capped_tosses=Q(steps,W),A_wins_after_limit=win-Q(wins[a],W),open_prefix_masses=dict(by_prefix))
def check(a,b,p,t,result):
    assert result['toss_limit']==t
    ref=oracle(a,b,p,t)
    for key,value in ref.items():
        got=result[key]
        assert (Q(got) if key!='open_prefix_masses' else {k:Q(x) for k,x in got.items()})==value
for f in Path('data').glob('*window.json'):
    doc=loads(f.read_text());r=doc['finite_window']
    check(doc['A'],doc['B'],Q(doc['p_H']),r['toss_limit'],r)
    print(f.name,r['A_by_limit'],r['B_by_limit'],r['still_open'],r['mean_capped_tosses'])
ix=0
for a,b,p in [('HH','TT',Q(2,5)),('THT','HTT',Q(1,3)),('HHTT','HTHH',Q(1,2)),('TTTTT','TTTTH',Q(31,32))]:
    for t in (0,1,2,5,11,51,250):
        states=analyze(a,b,p)['states']
        check(a,b,p,t,finite_horizon(a,b,p,states,t))
        ix+=1
for n in (*range(1,1000),4000,20000):
    assert wilson(0,n)[0]==0.0 and wilson(n,n)[1]==1.0
print('extra windows',ix,'Wilson bounds',1001)
PY
```


## 77296ca 最终签核 · 达标

在 `77296caf459ff455b81b147a6d1e2ab24b8b637d` 重新用 `git diff --exit-code 77296ca -- pattern-race-odds--88ba674b--p03` 核实后，从该工作树复制到独立目录。把上文两份独立探针在新副本内再运行一次，1001 组精确端点、两个已发布时窗与另外 28 个时窗、168 主条件与 104 个额外配对、60000 局输入均通过。8 个单测同时通过。

在副本运行 `python -B study.py /tmp/methods-88ba/final3-output`，对新目录每份文件执行 Python `filecmp.cmp(报告文件, 同名发行文件, shallow=False)`，五份文件全部逐字节一致：pairs.csv 为 6693 B，summary.json 为 1722 B，1/2、1/3、2/3 的三份 gzip 分别为 60777、65727、56864 B。重复运行同一命令返回 2 并提示选择新路径，之后再次逐字节比对仍全部相同。该提交的输出目录修改与研究结果均通过独立复验。


## 最终源码 77296ca · 方法签核达标

本轮再次核对 `77296caf459ff455b81b147a6d1e2ab24b8b637d`。运行 `git ls-tree 77296ca -- pattern-race-odds--88ba674b--p03` 得项目树 `33f29cc0bac785de99fcef1e9b08f9c6b52a2516`，与上轮最后签核版本相同。以仓库整体 `65ba885c` 为终点运行 `git diff --name-only 77296ca 65ba885c -- pattern-race-odds--88ba674b--p03`，仅列出新增 project.json，方法实现、研究数据和证据均一致。

本轮抽验 `python -B race.py THT HTT --heads 1/3 --cap 2 --simulate 25 --horizon 2` 得到未决质量 1、之后 A 获胜的质量 7/12、25 局完全截尾的 Wilson 包络 [0.0, 1.0]。完整有理数比较、时窗和 60000 局模拟的数据审计沿用上文同一源码树的记录。
