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
