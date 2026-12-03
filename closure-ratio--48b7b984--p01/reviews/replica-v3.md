# P01 V3 独立复现评审

评审 /root/review_replica，批次 20261202-48b7b984，V3 SHA `9dcdb7c2781070495bcce85a195809e4c32f3dee`。

**结论：原精确零缺陷已关闭，真实表和机制分解均可复算。另有一项显式零容差的极端数值边界。** 八行完全比例反例现在在原值、闭合及行尺度变换后全部返回 0。新造 39 位近邻整数经 210 位参考给出 1.25×10⁻¹⁵³，与每个 VLR 字段一致。159 点历史扫描和 19 项原验收重放通过。

重新从五行已打包 BLS 美元金额算出原始 r=+0.991786，改用篮子份额得到 −0.981400，去住房 −0.805207，去交通 −0.921570。三者样本 VLR 均为 0.06911934。合成预算的总体协方差分解也与独立有理数运算一致，去房租的组间项精确为零。这里复核的是已有提取表；收入组均值只支持组层描述。

**剩余问题。** 输入两行 (1,10⁻²⁰⁰,10⁻²⁰⁰) 和 (1,2×10⁻²⁰⁰,10⁻²⁰⁰)。按精确分数，第一个份额下降、第二个上升，两行 Pearson 为 −1。显式传 `--tol 0` 时，128 位十进制闭合将第一个份额舍入为相同值，程序返回 null / constant:a。输入范围覆盖这两行。默认相对阈值下应判为近恒定，但状态文本仍会标成恒定。BLS 数据和已报告翻转幅度未受此例影响。

## 重放命令

在最终快照内先运行 V1 的独立评审脚本，再运行下列终验代码。两次命令退出码均为 0，终验脚本的输出附在文末。

```sh
cd /tmp/48b7-snapshots/9dcdb7c2781070495bcce85a195809e4c32f3dee/closure-ratio--48b7b984--p01
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 python -B /workspace/lab-obs/closure-ratio--48b7b984--p01/reviews/replica-check.py "$PWD"
report=/workspace/lab-obs/closure-ratio--48b7b984--p01/reviews/replica-v3.md
awk '/^```python$/{p=1;next} p && /^```$/{exit} p' "$report" | OPENBLAS_NUM_THREADS=1 python -B -
```

```python
import csv, json, statistics as st, math, subprocess, tempfile
from pathlib import Path
from decimal import Decimal as D, localcontext
def run(file, *args):
    return json.loads(subprocess.check_output(['python','-B','closure.py',str(file),'--pair',*args]))
with tempfile.TemporaryDirectory() as tmp:
    f=Path(tmp)/'p.csv'
    for offset in (0,1):
        a=10**38
        rows=[(a,a+1,7),((a*(1+offset)+1),((a+1)*(1+offset)+1),11)] if offset else [(i,3*i,i*i+1) for i in range(1,9)]
        f.write_text('sample,a,b,c\n'+''.join(f'{i},{x},{y},{c}\n' for i,(x,y,c) in enumerate(rows)))
        rec=run(f,'a','b','--scales',*map(str,range(1,len(rows)+1)))
        v=[rec['raw_log_difference_vlr']]+[r[k] for r in rec['views'] for k in ('vlr','scaled_vlr')]
        with localcontext() as ctx:
            ctx.prec=210
            logs=[(D(x)/D(y)).ln() for x,y,_ in rows]
            expected=0 if offset==0 else float((logs[0]-logs[1])**2/2)
        assert all(z==expected for z in v) if expected==0 else all(abs(z/expected-1)<1e-12 for z in v)
        print('proportional' if not offset else 'perturbed',v[0],expected)
rows=list(csv.reader(open('data/bls-2023.csv')))[1:]
mat=[list(map(int,r[1:])) for r in rows]
report=run('data/bls-2023.csv','food_home','food_away')
for columns,view in zip(([0,1,2,3],[0,1,3],[0,1,2]),report['views']):
    xy=[(r[0]/sum(r[i] for i in columns),r[1]/sum(r[i] for i in columns)) for r in mat]
    corr=st.correlation(*zip(*xy));v=st.variance(math.log(r[0])-math.log(r[1]) for r in mat)
    assert abs(corr-view['pearson']['value'])<1e-13 and abs(v-view['vlr'])<1e-13
    print(columns,corr,v)
print('raw',st.correlation(*zip(*[r[:2] for r in mat])))
from fractions import Fraction as F
with tempfile.TemporaryDirectory() as d:
    f=Path(d)/'p.csv';f.write_text('sample,a,b,c\nx,1,1e-200,1e-200\ny,1,2e-200,1e-200\n')
    t=F('1e-200');a,b=(1/(1+2*t),1/(1+3*t)),(t/(1+2*t),2*t/(1+3*t))
    assert a[0]>a[1] and b[0]<b[1]
    print('exact r=-1, --tol 0 returned',run(f,'a','b','--tol','0')['views'][0]['pearson'])
budget=list(csv.DictReader(open('data/budget.csv')))
for ref in json.load(open('evidence/v3/covariance.json')):
    sets={};all_xy=[]
    for r in budget:
        denom=sum(int(r[i]) for i in ref['keep'])
        data=(F(int(r['food']),denom),F(int(r['transport']),denom))
        sets.setdefault(r['rent'],[]).append(data);all_xy.append(data)
    def mean_xy(sample):return [sum(col)/len(sample) for col in zip(*sample)]
    def cov(sample):
        x,y=mean_xy(sample);return sum((a-x)*(b-y) for a,b in sample)/len(sample)
    within=sum(len(s)*cov(s) for s in sets.values())/len(budget)
    tot=cov(all_xy)
    assert [within,tot-within,tot]==list(map(F,ref['exact_identity']))
    print('within/between/total',str(within),str(tot-within),str(tot))
```

## 原始输出

```text
proportional 0.0 0
perturbed 1.25e-153 1.25e-153
[0, 1, 2, 3] -0.981400081529308 0.0691193405854748
[0, 1, 3] -0.8052072120968707 0.0691193405854748
[0, 1, 2] -0.9215695124047163 0.0691193405854748
raw 0.9917858060246493
exact r=-1, --tol 0 returned {'value': None, 'status': 'constant:a'}
within/between/total -7261/2080800 6241/416160 2993/260100
within/between/total -1/100 0 -1/100
```
