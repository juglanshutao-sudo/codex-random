# P02 独立复现、反例与跨条件检验

**题目**　枚举全部边签名重算有限抽样

作者为 /root/p02，独立评审为 /root/replicate。评审未参与实现或读取另两项评审意见。基线提交为 `271605ea1505f4102597da5de1ffa6039adf0300`，本次核验仅限 `sign-permanent--cee797--p02` 目录。验收目标取自项目 brief.json 的 hypothesis、baseline、test 与 README 的实际结论。核查范围为 permanent.py、study.py、evidence/v1/{cases.json,draws.csv.gz,repeats.csv,summary.csv}。

**验收结论：通过。** 对八个默认邻接矩阵按置换展开找出全部匹配，保留每个单项式的置换奇偶与边集合。独立遍历原始边符号，无生成森林约简，无整数消元。557,312 份签名重算出的每个矩阵的完整估值分布都与公开分布相等。再按照记录的种子重建签名，验证全部 49,152 个有符号行列式及其平方，逐前缀重算 3,072 行分组统计及 32 行经验/理论汇总。独立重跑的四个成品文件与冻结数据按字节一致。

**跨条件。** 将输入改为全一 3×3 的 K₃,₃，预算 1、3、11，种子 53，重复 19 次。512 种签名中，320 种得 0，192 种得 16，故均值为 6，全零概率 5/8，单次相对方差 5/3。这个三正则图的匹配数和风险均超出二正则环数的解析式；一般矩阵入口给出正确分布，209 个抽样值、57 行重复统计、3 行汇总吻合。Hall 障碍图的相对误差和相对 MSE 空值也通过。参照覆盖小规模图的完整分布，未比较大图上其他估计器的时间或置信区间。未发现影响研究结论的缺陷，无修改要求。

**实跑命令。** 在临时目录设置 SRC 为冻结项目绝对路径；退出码均为 0。附录会通过 CLI 创建 K₃,₃ 实验。

```sh
export SRC=/tmp/ember-audits/271605ea1505f4102597da5de1ffa6039adf0300/sign-permanent--cee797--p02
python3 -B "$SRC/study.py" --out base02
diff -rq "$SRC/evidence/v1" base02
python3 -B p02.py
```

## 可保存为 p02.py 的独立复验程序

程序只读取冻结数据，在运行时的临时工作目录中产生另选输入的文件。复验新提交时将 SRC 指向该版本的项目目录。

```python
from pathlib import Path
import csv, gzip, json, hashlib, random, subprocess
from collections import Counter,defaultdict
from fractions import Fraction as F
from itertools import permutations
from math import isclose
import os
root=Path(os.environ['SRC'])
here=Path.cwd()
(here/'plain.json').write_text(json.dumps([[1]*3 for _ in range(3)]))
subprocess.run(['python3','-B',root/'study.py','--matrix','plain.json','--budgets','1,3,11','--repeats','19','--seed','53','--out','dense02'],check=True)
def check(p):
    man=json.loads((p/'cases.json').read_text())
    allobs=defaultdict(list)
    with gzip.open(p/'draws.csv.gz','rt') as f:
        for r in csv.DictReader(f):allobs[(r['case'],int(r['repeat']))].append((int(r['draw']),int(r['det']),int(r['score'])))
    allreps={(r['case'],int(r['repeat']),int(r['budget'])):r for r in csv.DictReader((p/'repeats.csv').open())}
    summary={(r['case'],int(r['budget'])):r for r in csv.DictReader((p/'summary.csv').open())}
    total_signings=0
    for name,meta in man['cases'].items():
        m=meta['matrix']; n=len(m);edges=[(i,j) for i in range(n) for j in range(n) if m[i][j]]; terms=[]
        for perm in permutations(range(n)):
            if all(m[i][j] for i,j in enumerate(perm)):
                parity=sum(perm[i]>v for i in range(n) for v in perm[i+1:])%2
                mask=sum(1<<edges.index((i,j)) for i,j in enumerate(perm))
                terms.append((mask,(-1)**parity))
        truth=len(terms); assert truth==meta['truth']
        def determinant(bits):
            return sum(sign*(-1 if (bits&mask).bit_count()%2 else 1) for mask,sign in terms)
        norm=2**len(edges); total_signings+=norm; law=Counter(determinant(bits)**2 for bits in range(norm))
        provided={int(s):v for s,v in meta['gauge_distribution'].items()}
        assert {k:F(v,norm) for k,v in law.items()}=={k:F(v,sum(provided.values())) for k,v in provided.items()}
        moments={b:[] for b in man['budgets']}
        for r in range(1,1+man['repeats']):
            stream=random.Random(int(hashlib.sha256(f"{man['seed']}|{json.dumps(m,separators=(',',':'))}|{r}".encode()).hexdigest(),16))
            raw=allobs[name,r]; assert len(raw)==max(moments); total=0
            for d,(index,det,score) in enumerate(raw,1):
                bits=sum((1-stream.getrandbits(1))<<e for e in range(len(edges)))
                actual=determinant(bits); assert (index,det,score)==(d,actual,actual**2); total+=actual**2
                if d in moments:
                    row=allreps[name,r,d];assert int(row['score_sum'])==total and float(row['mean'])==total/d and int(row['all_zero'])==(total==0)
                    assert (float(row['relative_error'])==(total-truth*d)/(truth*d)) if truth else row['relative_error']==''
                    moments[d].append(F(total,d))
        for b,vals in moments.items():
            row=summary[name,b];R=len(vals); mse=sum((v-truth)**2 for v in vals)/R
            assert float(row['observed_mean'])==float(sum(vals)/R) and float(row['observed_all_zero'])==sum(v==0 for v in vals)/R
            assert (float(row['observed_relative_mse'])==float(mse/truth**2)) if truth else row['observed_relative_mse']==''
            assert float(row['theory_all_zero'])==float(F(law[0],norm)**b)
            if truth:
                m1=sum(F(v*s,norm) for v,s in law.items())
                var=sum(F(s,norm)*(v-m1)**2 for v,s in law.items())
                assert m1==truth and float(row['theory_relative_mse'])==float(var/(truth*truth*b))
        if name=='custom':print('K3,3 signed law',dict(law),'matchings',truth)
    print(p.name,'edge-sign assignments',total_signings,'draws',sum(map(len,allobs.values())),'repeat-budget rows',len(allreps),'summary',len(summary))
check(root/'evidence/v1');check(here/'dense02')
```

## V3 终审追加

冻结提交 `f65563019bc9230d0f401cba9372d54b704205eb`。原作者与评审身份同上。以下复核针对本版的算法、运行入口和实际导出。

**复核通过，大预算下溢已关闭。** 以真实 CLI 重跑 K₂,₂ 的 1074 与 1075 抽。与 40 位精度独立计算的 2 的负预算次幂比较，相对误差均低于 10⁻²²。第二项导出 2.47032822920623272088284×10⁻³²⁴，单次精确底数仍为 1/2。

**校准新增量通过。** 冻结的 calibration.csv 分别从 V1 原始数据、K₄,₄ 的 repeats/cases 重跑，32 行和 3 行均逐字节相等。独立试算逐一枚举八个基准矩阵和新增 K₄,₄ 的全部原始边签名，用排列展开而非消元求平方。K₄,₄ 得 0、64、256 的整数计数依次是 43,264、21,504、768。再按各种分数各出现多少次直接枚举无序占数，以组合数计算份数；从样本相对误差平方的完整分布直接计算尾概率和 MSE 的抽样标准误，未使用作者的四阶矩推导。独立比对 35 行的精确尾部、标准误及经验超限个数（未定义行检查状态）。B=11 时超限 67/96，理论比例约 0.63342425024128862。符合固定图、独立重复与公开预算的解释。没有剩余复现阻塞。

在新建临时目录中，将下列程序保存为 check-v3.py 后，用同一冻结快照复跑。

```sh
export SRC=/tmp/ember-audits/f65563019bc9230d0f401cba9372d54b704205eb/sign-permanent--cee797--p02
python3 -B check-v3.py
```

```python
import csv,json,os,subprocess
from collections import Counter,defaultdict
from pathlib import Path
from fractions import Fraction as F
from decimal import Decimal,localcontext
from math import factorial,comb
from itertools import product,permutations
src=Path(os.environ['SRC'])
def read(p):return list(csv.DictReader(p.open()))
def dec(f):return Decimal(f.numerator)/Decimal(f.denominator)
def near(a,b):return abs(a-b)<Decimal('2e-22')*max(abs(b),Decimal(1))
def trial(m):
    n=len(m);edges=[(i,j) for i in range(n) for j in range(n) if m[i][j]]
    terms=[]
    for p in permutations(range(n)):
        if all(m[i][j] for i,j in enumerate(p)):
            sign=(-1)**sum(p[i]>p[j] for i in range(n) for j in range(i+1,n));mask=sum(1<<edges.index((i,j)) for i,j in enumerate(p));terms.append((sign,mask))
    return Counter(sum(s*(-1)**((v&mask).bit_count()%2) for s,mask in terms)**2 for v in range(2**len(edges)))
def hist(law,b):
    # Count unordered occupancies by choosing positions for each score class.
    def rec(vals,k,s,weight):
        if len(vals)==1:
            x=vals[0];yield s+x*k,weight*law[x]**k
        else:
            x=vals[0]
            for u in range(k+1):yield from rec(vals[1:],k-u,s+x*u,weight*comb(k,u)*law[x]**u)
    return list(rec(list(law),b,0,1))
for label,run,cal in [('default',src/'evidence/v1',src/'evidence/v3/calibration.csv'),('k44',src/'evidence/v3/k44',src/'evidence/v3/k44/calibration.csv')]:
    meta=json.loads((run/'cases.json').read_text());cases=meta['cases'];obs=defaultdict(list)
    for row in read(run/'repeats.csv'):obs[row['case'],int(row['budget'])].append(int(row['score_sum']))
    laws={name:trial(v['matrix']) for name,v in cases.items()}
    subprocess.run(['python3','-B',src/'calibrate.py','--run',run,'--out','cal.csv'],check=True,stdout=subprocess.DEVNULL)
    assert Path('cal.csv').read_bytes()==cal.read_bytes()
    for row in read(cal):
        n=row['case']; law=laws[n]; truth=cases[n]['truth'];b=int(row['budget']);R=int(row['repeats']);tol=F(row['tolerance'])
        if not truth:assert row['tail_status']=='relative_undefined';continue
        masses=hist(law,b);tot=sum(law.values())**b
        sq=lambda s:F((s-b*truth)**2,(b*truth)**2)
        tail=F(sum(w for s,w in masses if sq(s)>tol**2),tot);mean=sum(F(w,tot)*sq(s) for s,w in masses)
        var=sum(F(w,tot)*(sq(s)-mean)**2 for s,w in masses)/R
        with localcontext() as ctx:
            ctx.prec=50
            assert near(Decimal(row['theory_tail']),dec(tail)) and near(Decimal(row['theory_mse_se']),dec(var).sqrt())
        assert int(row['observed_tail_count'])==sum(sq(s)>tol**2 for s in obs[n,b])
    print(label,'rows',len(read(cal)),'laws',laws['custom'] if label=='k44' else len(laws))
subprocess.run(['python3','-B',src/'study.py','--matrix',src/'examples/k22.json','--budgets','1074,1075','--repeats','2','--out','k22'],stdout=subprocess.DEVNULL,check=True)
with localcontext() as ctx:
    ctx.prec=40
    for r in read(Path('k22/summary.csv')):
        expected=Decimal(2)**(-int(r['budget']));actual=Decimal(r['theory_all_zero'])
        assert abs(actual/expected-1)<Decimal('1e-22') and F(r['theory_single_p_zero'])==F(1,2)
        print(r['budget'],actual)
```
