# P03 独立复现、反例与跨条件检验

**题目**　验证交点、有限时域和请求重放

作者为 /root/p03，独立评审为 /root/replicate。评审未参与实现或读取另两项评审意见。基线提交为 `271605ea1505f4102597da5de1ffa6039adf0300`，本次核验仅限 `list-inertia--cee797--p03` 目录。验收目标取自项目 brief.json 的 hypothesis、baseline、test 与 README 的实际结论。核查范围为 model.py、experiment.py、reproduce.py、demo/{principal,reversed-short,two-items} 的配置、逐步、重复、轨迹、交点与汇总，以及 principal 的 figure-data.csv 和 cost-gap.png。

**验收结论：通过。** 实际打开图，横坐标是持续率，纵坐标给出每次请求的成本差，到 20% 附近曲线过零。对两种列表同时显式传播联合分布，主例的全部 101 个有限时域图点与作图数据一致（浮点容差 2×10⁻¹¹）。二分端点 51/256、205/1024 的平均差分别约 +0.000044327 和 −0.000133855。冻结的三个演示全量复现，18 个导出文件逐字节相等。重新生成请求并更新两个独立列表，逐个验证 3,072＋768＋192＝4,032 个随机复本的三类成本、相邻重数、请求计数和共 744 个公开的逐步事件。分别重算配对标准误。各演示汇总中的平稳成本另与经 2,500 次转移后的当步成本数值比较，容差同上。

**独立反例。** 取含零权重的四元素列表，权重 0,3,1,2，初态 3,1,0,2，时域 5；对所有 3⁵ 条实际可能请求词用有理数直接求和。持续率 0、2/5、7/8、1 的精确平均差分别为 211/2592、−4569/100000、−211027/1966080、−1/10，四项均与 CLI 相符。种子 98173、17 条轨迹的 2/5 样本却显示 +1/17，近似区间 [−0.04069,+0.15834] 未涵盖真值 −0.04569。这条数据说明小复本正态区间和样本优势方向都可能失手，符合作者说明。主例论断由精确期望支撑。未认证全部零点或所有马尔可夫输入的性质，未见阻断缺陷。

**实跑命令。** 在临时目录设置 SRC 为冻结项目绝对路径，使用尚不存在的 new03。三条均为 0。

```sh
export SRC=/tmp/ember-audits/271605ea1505f4102597da5de1ffa6039adf0300/list-inertia--cee797--p03
python3 -B "$SRC/reproduce.py"
python3 -B "$SRC/experiment.py" --initial 3,1,0,2 --weights 0,3,1,2 --rho 0,2/5,7/8,1 --steps 5 --replicates 17 --seed 98173 --limit --out new03
python3 -B p03.py
```

## 可保存为 p03.py 的独立复验程序

程序只读取冻结数据，在运行时的临时工作目录中产生另选输入的文件。复验新提交时将 SRC 指向该版本的项目目录。

```python
from pathlib import Path
import itertools,random,csv,json,statistics
from functools import lru_cache
from fractions import Fraction as F
from collections import defaultdict,Counter
import os
root=Path(os.environ['SRC'])
@lru_cache(None)
def play(mt,tr,x):
    i,j=mt.index(x),tr.index(x)
    m,t=list(mt),list(tr);m.insert(0,m.pop(i));t.insert(max(0,j-1),t.pop(j))
    return (tuple(m),tuple(t),x),i+1,j+1
def close(a,b): assert abs(float(a)-float(b))<2e-11,(a,b)
def finite_joint(conf,rho,steps):
    w=conf['weights']; start=tuple(conf['initial']);mass={(start,start,None):1.}; cur=[]
    for s in range(steps):
        dst=defaultdict(float);m=t=0
        for (om,ot,previous),p in mass.items():
            for x,wx in enumerate(w):
                prob=(wx/sum(w) if previous is None else (1-rho)*wx/sum(w)+(x==previous)*rho)*p
                if not prob:continue
                state,c,d=play(om,ot,x);dst[state]+=prob;m+=prob*c;t+=prob*d
        mass=dst;cur.append((m,t))
    return cur
def direct_words(conf,r):
    w=conf['weights']; ini=tuple(conf['initial']);s=conf['steps'];m=t=F(0)
    for word in itertools.product([i for i,v in enumerate(w) if v], repeat=s):
        om=ot=ini;cm=ct=0; p=F(w[word[0]],sum(w));prev=None
        for x in word:
            if prev is not None:p*=r*(prev==x)+(1-r)*F(w[x],sum(w))
            (om,ot,prev),c,d=play(om,ot,x);cm+=c;ct+=d
        m+=cm*p/s;t+=ct*p/s
    return m-t
def read(p,name):return list(csv.DictReader((p/name).open()))
for p in [root/'demo/principal',root/'demo/reversed-short',root/'demo/two-items',Path('new03')]:
    conf=json.loads((p/'config.json').read_text());s=conf['steps'];w=conf['weights'];ini=tuple(conf['initial'])
    by_r={row['rho']:row for row in read(p,'summary.csv')}
    grouped=defaultdict(list); traces=defaultdict(list)
    for rep in read(p,'replicates.csv'):grouped[rep['rho']].append(rep)
    for item in read(p,'trace.csv'):traces[item['rho']].append(item)
    checkseed=random.Random(conf['seed'])
    for tag,summary in by_r.items():
        r=F(tag);ms=[];ts=[]; ss=[];ds=[]
        curve=finite_joint(conf,float(r),s)
        expected=[sum(v)/s for v in zip(*curve)]
        for k,v in zip(('exact_mtf','exact_transpose'),expected):close(summary[k],v)
        if s<=5:
            exact=direct_words(conf,r)
            close(summary['exact_gap'],exact)
            if p.name=='new03': print('rho',tag,'finite difference',exact)
        stationary=finite_joint(conf,float(r),2500)[-1]
        if summary['stationary_mtf']:
            close(summary['stationary_mtf'],stationary[0]);close(summary['stationary_transpose'],stationary[1])
        for rep in grouped[tag]:
            seed=checkseed.getrandbits(64);assert seed==int(rep['seed'])
            gen=random.Random(seed); om=ot=ini;prev=None; counts=Counter(); flat=[i for i,val in enumerate(w) for _ in range(val)]
            ranks=sorted(range(len(w)), key=lambda i:-w[i])
            totals=[0,0,0];repeated=0
            for j in range(s):
                if prev is None or gen.randrange(r.denominator)>=r.numerator:x=flat[gen.randrange(len(flat))]
                else:x=prev
                repeated+=(x==prev);(om,ot,prev),m,t=play(om,ot,x);st=ranks.index(x)+1;counts[x]+=1
                for k,v in enumerate((m,t,st)):totals[k]+=v
                if rep['replicate']=='0':
                    assert [int(traces[tag][j][k]) for k in ('request','mtf_cost','transpose_cost','static_cost')]==[x,m,t,st]
            assert totals==[int(rep[k]) for k in ('mtf_total','transpose_total','static_total')]
            assert repeated==int(rep['adjacent_repeats']) and all(counts[i]==int(rep['count_'+str(i)]) for i in range(len(w)))
            ms.append(totals[0]/s);ts.append(totals[1]/s);ss.append(totals[2]/s);ds.append((totals[0]-totals[1])/s)
        for k,v in zip(('sample_mtf','sample_transpose','sample_static','sample_gap','paired_se'),(statistics.mean(ms),statistics.mean(ts),statistics.mean(ss),statistics.mean(ds),statistics.stdev(ds)/len(ds)**.5)):close(summary[k],v)
    for bracket in json.loads((p/'crossings.json').read_text())['strict_sign_changes']:
        for side in ('lo','hi'):
            diffs=[m-t for m,t in finite_joint(conf,float(F(bracket[side])),s)]
            close(sum(diffs)/s,bracket[side+'_gap'])
    print(p.name,sum(map(len,grouped.values())),'seeded traces replayed',sum(map(len,traces.values())),'stored events')
p=root/'demo/principal'
for row in read(p,'figure-data.csv'):
    ca=finite_joint(json.loads((p/'config.json').read_text()),float(row['rho']),60)
    close(sum(m-t for m,t in ca)/60,row['finite_gap'])
print('101 finite curve points reproduced')
```

## V3 终审追加

冻结提交 `f65563019bc9230d0f401cba9372d54b704205eb`。原作者与评审身份同上。以下复核针对本版的算法、运行入口和实际导出。

**复核通过，罕见事件的假零宽区间已关闭。** 对 9998:1:1、完全持续、T=3 的 512 个复本，实跑全部成对总成本相等；初始第 3 位唯一多耗一个总比较，精确平均差为 −1/30000。命令行报告 no_sample_variation，将正态上下限留空，有界区间 [−0.1600538,+0.1600538] 包含这个值。V1 独立评审指出的小样本正态近似仍可能猜错方向，其余非退化样本区间仍应按近似解读。

**V3 全域证书核验通过。** 以复制/重抽赔率 q=0,1,…,T−1 逐点构建新的两规则联合状态递推，独立计算有限期两种平均成本，全程使用整数权重与分数。在每个点逐一比较冻结文件的两个 Bernstein 多项式。主例 60 点、逆序短期 4 点、两元素 60 点全部严格相等。因为两边乘以 (1+q)^(T−1) 均为次数最多 T−1 的多项式，T 个不同点的一致性认证了整个多项式。读取符号变化和端点直接验证主例恰一内根，证书区间 [51/256,13/64] 两端异号；逆序短期无根，两元素恒等为零。另实际运行 reproduce.py，四个正常入口导出的 8+8+8+6 个文件逐字节吻合。多变号的一般曲线仍只保证 Descartes 上界；本组三例均可定性。没有剩余复现阻塞。

在新建临时目录中，将下列程序保存为 check-v3.py 后，用同一冻结快照复跑。

```sh
export SRC=/tmp/ember-audits/f65563019bc9230d0f401cba9372d54b704205eb/list-inertia--cee797--p03
python3 -B check-v3.py
python3 -B "$SRC/reproduce.py"
```

```python
from pathlib import Path
import os,csv,json,subprocess
from fractions import Fraction as F
from functools import lru_cache
from math import comb
from collections import defaultdict
src=Path(os.environ['SRC'])
read=lambda p:list(csv.DictReader(p.open()))
@lru_cache(None)
def transition(mt,tr,i):
    a,b=list(mt),list(tr);l,r=mt.index(i),tr.index(i)
    a.insert(0,a.pop(l));b.insert(max(0,r-1),b.pop(r))
    return (tuple(a),tuple(b),i),l+1,r+1
def joint(weights,initial,steps,q):
    # Hold copy/redraw odds fixed at q. Propagate both lists together
    # in one integer dynamic program, without conditioning on copy count.
    total=sum(weights);start=tuple(initial);layer={}
    for i,v in enumerate(weights):
        if v:
            state,a,b=transition(start,start,i);layer[state]=(v,v*a,v*b)
    for t in range(1,steps):
        nxt=defaultdict(lambda:[0,0,0])
        for (m,n,last),(mass,cm,cn) in layer.items():
            for i,base in enumerate(weights):
                w=base+(i==last)*q*total
                if not w:continue
                state,a,b=transition(m,n,i);res=nxt[state]
                res[0]+=mass*w;res[1]+=(cm+mass*a)*w;res[2]+=(cn+mass*b)*w
        layer=nxt
    z=sum(v[0] for v in layer.values())
    return [F(sum(v[j] for v in layer.values()),z*steps) for j in (1,2)]
for kind in ('principal','reversed-short','two-items'):
    p=src/'demo'/kind;cfg=json.loads((p/'config.json').read_text());co=read(p/'bernstein.csv');d=len(co)-1
    assert d==cfg['steps']-1
    for q in range(d+1):
        oracle=joint(cfg['weights'],cfg['initial'],cfg['steps'],q)
        for role,val in zip(('conditional_mtf','conditional_transpose'),oracle):
            assert val==sum(F(row[role])*comb(d,i)*q**i for i,row in enumerate(co))/(1+q)**d
    signs=[]
    for row in co:
        gap=F(row['conditional_mtf'])-F(row['conditional_transpose']);assert gap==F(row['gap'])
        if gap:signs.append(1 if gap>0 else -1)
    variations=sum(a!=b for a,b in zip(signs,signs[1:]))
    cert=json.loads((p/'certificate.json').read_text());assert cert['sign_variations_ignoring_zeros']==variations
    assert (cert['interior_count']=='infinite') if not signs else cert['interior_count']==variations
    if kind=='principal':
        br=cert['unique_interior_bracket'];pts=[F(br[s]) for s in ('lo','hi')]
        vals=[sum(comb(d,i)*F(r['gap'])*x**i*(1-x)**(d-i) for i,r in enumerate(co)) for x in pts]
        assert vals[0]>0>vals[1] and list(map(F,(br['lo_gap'],br['hi_gap'])))==vals
    print(kind,'exact finite rational evaluations',len(co),'sign changes',variations,'count',cert['interior_count'])
subprocess.run(['python3','-B',src/'experiment.py','--weights','9998,1,1','--rho','1','--steps','3','--replicates','512','--limit','--out','rare03'],check=True,stdout=subprocess.DEVNULL)
p=Path('rare03');row=read(p/'summary.csv')[0]; reps=read(p/'replicates.csv')
assert all(int(r['mtf_total'])==int(r['transpose_total']) for r in reps)
# Last initial item, probability 1/10000, costs 3+1+1 vs. 3+2+1; others tie.
assert abs(float(row['exact_gap'])+1/30000)<1e-17 and abs(float(row['exact_gap']))>0
assert row['ci_status']=='no_sample_variation' and not row['approx_ci95_low'] and not row['approx_ci95_high']
assert F(row['bounded_ci95_low'])<F(-1,30000)<F(row['bounded_ci95_high'])
print('rare 512 equal sampled totals, exact gap -1/30000,',row['ci_status'])
```
