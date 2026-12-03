# P16 独立复现终验

评审 /root/review_replica，批次 20261202-48b7b984，最终 SHA `3909097d63948f07e4c47202d0eab1592ff75025`。

**结论：临界载荷和固定物理尺度下的网格误差均通过分数独立复算。** 原 768 格、24 个额外有理工况与 5 个控制均重跑通过。对称平障碍采用另一条途径，逐个尝试最左支点，在两侧以离散载荷的二次函数求弦形，在接触区置零。仅接受位移、反力及互补积满足约束者，再检查分片直线和连续解析解的端点与驻点。八种原网格的首支点、最大节点误差、最大曲线误差、总反力全部逐分数一致。

N=64 的节点误差是零，节点间最大误差仍为 1/32768；N=65 的节点误差为 1/135200，总反力为 8319/16640。新增 N=10、11 两个相位得到最左承重点 3/10、3/11，都在真实 1/4 的右侧，说明正文中偏向左侧的结果仅适用于原错开组。尖峰例的两组临界载荷 1/3、1 与 2/5、4 均用公开 CLI 在左右 1/100000 及临界点复查；第三种新刚度给出 77/97 和 11/3。接触边界、场误差及支反力比较仍限于这条一维、固定张力、均布载荷的弦。

## 重放命令

在最终快照内先运行 V1 的独立评审脚本，再运行下列终验代码。两次命令退出码均为 0，终验脚本的输出附在文末。

```sh
cd /tmp/48b7-snapshots/3909097d63948f07e4c47202d0eab1592ff75025/string-obstacle--48b7b984--p16
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 python -B /workspace/lab-obs/string-obstacle--48b7b984--p16/reviews/replica-check.py "$PWD"
report=/workspace/lab-obs/string-obstacle--48b7b984--p16/reviews/replica-final.md
awk '/^```python$/{p=1;next} p && /^```$/{exit} p' "$report" | OPENBLAS_NUM_THREADS=1 python -B -
```

```python
import csv
from fractions import Fraction as F
from pathlib import Path
import tempfile,json,subprocess
def truth(x): return max(F(0),F(1,4)-x,x-F(3,4))**2/2
def solution(n):
    d=F(1,n);h=F(1,32)
    for m in range(1,n//2+1):
        xm=m*d
        u=[]
        for i in range(n+1):
            x=min(i,n-i)*d
            u.append(h-(h/xm+xm/2)*x+x*x/2 if x<xm else F(0))
        r=[(2*u[i]-u[i-1]-u[i+1])/d+d for i in range(1,n)]
        if min(r)>=0 and min(u)>=0 and all(a*b==0 for a,b in zip(u[1:],r)): break
    else: raise AssertionError(n)
    err=F(0)
    for i in range(n):
        a=i*d;b=a+d;slope=(u[i+1]-u[i])/d
        for x in (a,b,F(1,4),F(3,4),F(1,4)+slope,F(3,4)+slope):
            if a<=x<=b: err=max(err,abs(u[i]+slope*(x-a)-truth(x)))
    return u,r,err
rows=list(csv.DictReader(open('evidence/mesh_metrics.csv')))
for row in rows:
    n=int(row['N']);d=F(1,n);u,r,profile=solution(n)
    actual=[(r.index(next(a for a in r if a>0))+1)*d,max(abs(v-truth(i*d)) for i,v in enumerate(u)),profile,sum(r)]
    assert actual==list(map(F,[row[k] for k in ('left_support','nodal_max_error','profile_max_error','sum_reaction')]))
    print(n,*map(str,actual))
with tempfile.TemporaryDirectory() as tmp:
    for n in (10,11):
        u,r,err=solution(n)
        f=Path(tmp)/'case.json';f.write_text(json.dumps({'ends':['1/32']*2,'k':[n]*n,'p':[f'1/{n}']*(n-1),'h':[0]*(n-1)}))
        out=json.loads(subprocess.check_output(['python','-B','string_lab.py',str(f)]))['envelope']
        assert list(map(F,out['u']))==u and list(map(F,out['r']))==r
        print('new-phase',n,'support',F(next(i+1 for i,v in enumerate(r) if v>0),n),'total',sum(r),'profile',err)
from itertools import product
with tempfile.TemporaryDirectory() as tmp:
    for k in ((1,1,1,1),(1,4,F(1,2),2),(5,F(11,3),F(7,5),F(3,2))):
        a,b=k[1:3]
        q3=F(a*b)/(a+2*b);q2=F(a)
        for q,label in ((q3,2),(q2,1)):
            for delta,expected in ((-F(1,100000),'clear'),(F(0),'touch'),(F(1,100000),'bearing')):
                f=Path(tmp)/'test.json';f.write_text(json.dumps({'ends':[0,0],'k':list(map(str,k)),'h':[1,0,0],'p':[str(q+delta)]*3}))
                rec=json.loads(subprocess.check_output(['python','-B','string_lab.py',str(f),'--oracle']))
                assert rec['envelope']['state'][label]==expected and rec['envelope']['u']==rec['oracle']['u']
        print('transitions',list(map(str,k)),str(q3),str(q2))
```

## 原始输出

```text
8 1/4 0 1/512 1/2
9 2/9 1/2592 961/663552 143/288
16 1/4 0 1/2048 1/2
17 4/17 1/9248 3969/9469952 543/1088
32 1/4 0 1/8192 1/2
33 8/33 1/34848 16129/142737408 2111/4224
64 1/4 0 1/32768 1/2
65 16/65 1/135200 2601/88604672 8319/16640
new-phase 10 support 3/10 total 59/120 profile 121/115200
new-phase 11 support 3/11 total 263/528 profile 2209/2230272
transitions ['1', '1', '1', '1'] 1/3 1
transitions ['1', '4', '1/2', '2'] 2/5 4
transitions ['5', '11/3', '7/5', '3/2'] 77/97 11/3
```
