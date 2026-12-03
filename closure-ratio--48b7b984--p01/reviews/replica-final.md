# P01 V4 独立终验

评审 /root/review_replica，批次 20261202-48b7b984，最终 SHA `f4f230c0005c9632fe8d68025972de995e9474a2`。

**通过独立复现验收。** V3 记录的极端份额误判已关闭。两行原反例在 `--tol 0` 下返回 r=−1、defined，默认阈值下的近恒定状态与精确分数判定相符。此前的定位与数值保存在 [V3 评审](replica-v3.md)。

- 新造四行输入分别取 10⁻²⁰⁰、10⁻⁸⁰⁰、10⁻⁵⁰⁰⁰ 的小分量；每种数量级覆盖混合相关、同向及严格恒定三种情形。在两个分母、两种阈值、非均匀行尺度下，以独立有理数份额的相对极差和归一化后的相关计算核对。36 个视图条件的原始与放缩相关、状态和逐行分母均相符。混合组为 −0.1472642081，同向组为 +1，严格恒定组返回 constant:a。
- 八行完全比例样本的原始与闭合 VLR 精确返回零。新造 39 位相邻比值的 210 位对照仍为 1.25×10⁻¹⁵³。原专项四行反转 +0.854301→−0.944432，159 点扫描、固定总额对照和 19 个原作者检查均复现。
- BLS 五个分组的美元均值相关 +0.991786，三种分母下的份额相关分别为 −0.981400、−0.805207、−0.921570，样本 VLR 均为 0.06911934。合成预算按租金组的协方差分解和删项后组间项归零均以有理数核验。

**适用边界。** 份额显示为 16 个有效数字，极端条件可使两条已显示的份额相同。严格复算须结合输入和逐行完整分母。上述 BLS 复核使用打包的五组调查均值，无法由此推断个体家庭的相关性；这里只计小表正确性，尚未测量大样本与五千数量级落差并存时的吞吐量。

## 重放命令

在以下冻结目录运行，两条实测命令的退出码均为 0。第二条命令抽取本报告中的独立核验代码。

```sh
cd /tmp/48b7-snapshots/f4f230c0005c9632fe8d68025972de995e9474a2/closure-ratio--48b7b984--p01
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 python -B /workspace/lab-obs/closure-ratio--48b7b984--p01/reviews/replica-check.py "$PWD"
report=/workspace/lab-obs/closure-ratio--48b7b984--p01/reviews/replica-final.md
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
    got=run(f,'a','b','--tol','0')['views'][0]['pearson']; assert got=={'value':-1,'status':'defined'}
    print('original reproducer',got)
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
with tempfile.TemporaryDirectory() as tmp:
    f=Path(tmp)/'extreme.csv'
    scans=0
    for exponent in (200,800,5000):
        for label,noise in [('mixed',(7,1,6,3)),('positive',(13,10,7,4)),('constant',(8,7,6,5))]:
            rows=[('1',f'{i}e-{exponent}',f'{m}e-{exponent}') for i,m in enumerate(noise,1)]
            f.write_text('sample,a,b,c\n'+''.join(f'{j},{x},{y},{z}\n' for j,(x,y,z) in enumerate(rows)))
            for tol in ('0','1e-12'):
                data=run(f,'a','b','--tol',tol,'--scales','1e-5000','2','3','1e5000')
                for w,rec in zip((3,2),data['views']):
                    xy=[tuple(F(v)/sum(map(F,r[:w])) for v in r[:2]) for r in rows]
                    xx,yy=zip(*xy)
                    span=max(xx)-min(xx);target=F(tol)
                    if span==0: status,corr='constant:a',None
                    elif span/max(xx)<=target: status,corr='near_constant:a',None
                    else:
                        # Individually normalize before conversion to finite floats for a separate reference.
                        x=[float((v-min(xx))/span) for v in xx]
                        y=[float((v-min(yy))/(max(yy)-min(yy))) for v in yy]
                        status,corr='defined',st.correlation(x,y)
                    for k in ('pearson','scaled_pearson'):
                        val=rec[k]
                        assert val['status']==status and (val['value'] is None if corr is None else abs(val['value']-corr)<1e-13)
                    assert all(F(D(o['denominator']))==sum(map(F,r[:w])) for o,r in zip(rec['rows'],rows))
                    scans+=1
                if tol=='0': print('exponent',exponent,label,data['views'][0]['pearson'])
    print('span/scale/denominator cases',scans)
```

## 原始输出

```text
proportional 0.0 0
perturbed 1.25e-153 1.25e-153
[0, 1, 2, 3] -0.981400081529308 0.0691193405854748
[0, 1, 3] -0.8052072120968707 0.0691193405854748
[0, 1, 2] -0.9215695124047163 0.0691193405854748
raw 0.9917858060246493
original reproducer {'value': -1.0, 'status': 'defined'}
within/between/total -7261/2080800 6241/416160 2993/260100
within/between/total -1/100 0 -1/100
exponent 200 mixed {'value': -0.1472642081021448, 'status': 'defined'}
exponent 200 positive {'value': 1.0, 'status': 'defined'}
exponent 200 constant {'value': None, 'status': 'constant:a'}
exponent 800 mixed {'value': -0.1472642081021448, 'status': 'defined'}
exponent 800 positive {'value': 1.0, 'status': 'defined'}
exponent 800 constant {'value': None, 'status': 'constant:a'}
exponent 5000 mixed {'value': -0.1472642081021448, 'status': 'defined'}
exponent 5000 positive {'value': 1.0, 'status': 'defined'}
exponent 5000 constant {'value': None, 'status': 'constant:a'}
span/scale/denominator cases 36
```
