# P01–P04 独立方法与实现审查

评审任务为 `/root/research_methods`。取证对象是 `6d0e73acc` 中四项目的实际 Python 源码与原始结果。P01 的实验条件取同版本 README，P02–P04 取同版本 `docs/protocol.md`。环境为 Linux、Python 3.12.14。评审从 Git 对象单独提取四个目录，在临时目录运行代码，没有修改项目文件。下文将默认研究结论与自定义输入的实现问题分别注明。复核对象限于该提交。

## P01 有限批次抽检

默认方案的全部 164 行质量表、1,126 行联合质量均与独立首达公式精确一致。对拒收界，令目标标记为次品，第 k=c+1 个标记恰在 t 次出现的概率等于前 t−1 次的超几何计数恰为 k−1 的概率乘以余下标记比例。接收界换为合格品、k=n−c。双边同一路径两种边界至多命中一种，末次质量用固定决策的超几何概率减去先前同决策累计质量。此算法不执行作者的状态递推。以种子 1824 随机抽出 150 组 N=9–200、n≤50 的输入，四种模式的 600 份联合分布逐项相同，覆盖圆整或舍入可能掩盖的误差。指标按件数，以相同抽样次序、相同判定和已知组成的有限批为比较条件。默认结论通过，无需修正。该检查不能推出现实生产线的货币节省。

## P02 缺货透镜

从三条隔离的随机流按协议重建 256 行试验。独立风险分母直接数 `D>=t and C>t`，分子数 `D==t and C>t`；只用于复核生成器，两式在观测数据上分别等价于“销售达到 t 且容量大于 t”及“销售恰为 t 且容量大于 t”。核对了所有订单、成本、弃权、相同留出需求和八行聚合。mixed/192 以同一组选定订单直接按已知五点总体积分，校正减原始的平均每日损失为 −933/320，有限留出的报告值为 −2.859665。总体最优为 q=8，损失 287/50。32 个独立种子是蒙特卡罗重复单位；其他库存机制和训练规模使用相同种子，不能额外增加主比较的样本数。主结论通过。

**P02-M1，待负责人 P02 修复并独立复验。** 输出的两张表可能属于不同次运行。令既有 `trials.csv` 包含原结果，而 `summary.csv` 为同名目录，运行失败仍替换了 `trials.csv`。退出码 1，末行已是本次试验 `mixed,0,32,4,4,1,21,1,5,13,13,8,30,32,12,2,20`。单表原子替换不能保证一次试验的成套状态。请为两件成果提供一致发布行为，覆盖失败重跑和竞争写入，并检查两表与配置对应。复现可在空临时目录运行：

```sh
d=$(mktemp -d)
printf 'prior trial data\n' > "$d/trials.csv"
mkdir "$d/summary.csv"
python stockout.py study --out "$d" --seeds 1 --train 32 --regimes mixed --test 4
tail -1 "$d/trials.csv"
```

## P03 端点勘测

逐行复算 96,096 个误差，独立从剖面选取 96 个条件的边缘、内部与全局最大值，检查 288 个扰动增益的输入范数、比例与证书上界。24 个默认符号见证与所存高精度值的相对差全部小于 1e−13。默认 1,001 点网格中，等距节点从 17 加至 33，Runge 函数的 FH3 边缘误差从 0.0100595285 降至 0.0000624732，多项式误差从 14.3862684 升至 5058.9598411。相同布局、节点、响应与扰动的比较公平。默认网格结论通过。

**P03-M1，待负责人 P03 处理并独立复验。** 在支持的等距 N=49、d=46，查询 −0.99，按计算出的系数符号构成节点数据，二进制双精度范数为 712893733346.2909，70 位独立定义求值为 712934088769.7421，相对差 5.66e−5。数学范数公式可以精确，输出的双精度数带有求值误差。建议在自定义病态配置中输出见证相对差并标明可用精度。另一个合法输入 N=33、grid=33 恰好全部测在节点上，等距多项式的 Runge 边缘误差为零；同样本换 65 和 1,001 个测点分别得 2962.8166074 和 5058.9598411。给无独立探针的结果添加可见诊断。现有证据只描述离散测试网格。

**P03-M2，待负责人 P03 对照协议复验。** 协议约定报告三个区域的最大误差及出现位置。`clean.csv` 只列 `edge_x`、`inner_max`、`global_max`，后两处坐标需要读者从剖面重新找出。请补全坐标及并列最大时的选择规则，或把可执行的剖面查询作为显式输出途径。

## P04 席位悖论

重新枚举 792 个三组、1,972 个四组互质无序人口向量，使用不同的 Hamilton 实现，按所有余席候选子集的余数总分取最大值。对 82,920 个席位步，逐行核对带别、两端唯一性、排除、必然/可能、固定编号事件等标记。最小证书为总人口 7、三组、起始 3 席、人口 (1,3,3)。一致编号从小到大时，低带与高带的事件数为 64/7,470 和 2,595/59,250；改为大编号优先时分别为 65/7,470 和 2,558/59,250。编号偏好能改变精确数目，反向规则仍保留本格点的方向。平票已排除的主比较与编号无关。对低带与高带逐步选择任意合法端点所给的区间仅是外界。默认最小性与主比较通过，未发现必须修正的数学问题。

## 独立复算代码

以下四个 Python 代码块按 P01、P02、P03、P04 排列。每个代码块可另存后在含上述四个项目目录的仓库根目录运行。所有结果均读取对应 Git 版本的 CSV、JSON 或 CLI 导出。

### P01

```python
import csv,sys,random
from pathlib import Path
from math import comb
from fractions import Fraction as F
from collections import defaultdict
p=next(Path.cwd().glob('lot-*'))
sys.path.insert(0,str(p)); import curtail
def prob(n,k,m):
    if not (0<=k<=n and 0<=m-k<=N-n and 0<=m<=N): return F(0)
    return F(comb(n,k)*comb(N-n,m-k),comb(N,m))
def oracle(N0,D,n,c,mode):
    # prob(K_t=k) * probability the next draw crosses its boundary.
    P=sum(prob(D,k,n) for k in range(c+1))
    pools={'accept':P,'reject':1-P}
    z={}
    for t in range(n):
        for out,count,threshold,enable in [('reject',D,c+1,mode in ('both','reject-only')),('accept',N-D,n-c,mode in ('both','accept-only'))]:
            if not enable:continue
            if t==0: w=F(threshold==0)
            elif threshold>0: w=prob(count,threshold-1,t-1)*F(count-threshold+1,N-t+1)
            else:w=F(0)
            if w: z[t,out]=w;pools[out]-=w
    for out,v in pools.items():
        if v:z[n,out]=v
    return z
def load(name):return list(csv.DictReader((p/'results'/name).open()))
raw=defaultdict(dict)
for row in load('stops.csv'):raw[int(row['D']),row['mode']][int(row['t']),row['decision']]=F(row['joint_probability'])
N=40
for row in load('quality.csv'):
    D=int(row['D']); mode=row['mode'];pmf=oracle(N,D,15,2,mode)
    assert pmf==raw[D,mode]
    mean=sum(t*w for (t,o),w in pmf.items());early=sum(w for (t,o),w in pmf.items() if t<15);accept=sum(w for (t,o),w in pmf.items() if o=='accept')
    assert [accept,1-accept,mean,15-mean,early]==[F(row[k]) for k in ('p_accept','p_reject','mean_inspected','mean_saved','p_early')]
r=random.Random(1824)
for z in range(150):
    N=r.randint(9,200);D=r.randrange(N+1);n=r.randrange(min(N,50)+1);c=r.randrange(n+1)
    for mode in curtail.MODES:assert oracle(N,D,n,c,mode)==curtail.distribution(N,D,n,c,mode)
print('164 summaries,',sum(map(len,raw.values())),'joint masses, 600 expanded parameter/mode checks exactly match')
```

### P02

```python
import csv,random,statistics,math
from fractions import Fraction as F
from collections import Counter,defaultdict
from pathlib import Path
p=next(Path.cwd().glob('stockout-*'))
support=[1,3,5,8,13]; weights=[10,20,28,26,16]; demands=[x for x,w in zip(support,weights) for _ in range(w)]
def cost(q,d):return 4*max(d-q,0)+max(q-d,0)
def popcost(q):return F(sum(w*cost(q,d) for d,w in zip(support,weights)),100)
print('population optimum',min((popcost(i),i) for i in range(20)))
out=defaultdict(list); exact=[]
for row in csv.DictReader((p/'evidence/trials.csv').open()):
    regime=row['regime'];n,seed,m=map(int,[row['train_n'],row['seed'],row['test_n']])
    r,c,test=(random.Random(f'stockout-lens-v1/{seed}/{s}') for s in ['demand','cap','test'])
    xs=[r.choice(demands) for _ in range(n)]
    cs={'open':lambda d:14,'mixed':lambda d:c.choice([2,2,2,2,5,5,9,9,14,14]),'closed':lambda d:5,'informative':lambda d:1 if d<=5 else 14}
    obs=[(d,cs[regime](d)) for d in xs];sales=[min(d,k) for d,k in obs]
    survival=F(1);km=None
    for t in sorted(set(sales)):
        exposed=sum(d>=t and k>t for d,k in obs)
        events=sum(d==t and k>t for d,k in obs)
        if exposed:survival*=1-F(events,exposed)
        if km is None and survival<=F(1,5):km=t
    naive=sorted(sales)[(4*n+4)//5-1]
    q=km if km is not None else naive;testd=Counter(test.choice(demands) for _ in range(m))
    totals=[sum(a*cost(z,d) for d,a in testd.items()) for z in [naive,q,8]]
    got=[int(row[x]) for x in ['naive_total','policy_total','oracle_total','paired_total','oracle_gap_total']]
    assert got==totals+[totals[1]-totals[0],totals[1]-totals[2]]
    assert [naive,km,q,8]==[int(row[x]) if row[x] else None for x in ['naive_q','km_q','policy_q','oracle_q']]
    assert sum(d>=k for d,k in obs)==int(row['sold_out']) and 1-survival==F(row['final_cdf'])
    delta=(totals[1]-totals[0])/m;out[regime,n].append((delta,km,*[v/m for v in totals]))
    if regime=='mixed' and n==192:exact.append(popcost(q)-popcost(naive))
for row in csv.DictReader((p/'evidence/summary.csv').open()):
    z=out[row['regime'],int(row['train_n'])]; d=[x[0] for x in z]; assert len(z)==int(row['seeds'])
    assert [sum(x[1] is None for x in z),sum(x<0 for x in d),d.count(0),sum(x>0 for x in d)]==[int(row[k]) for k in ['unreached','wins','ties','losses']]
    assert [round(x,6) for x in ([statistics.mean(x[i] for x in z) for i in [2,3,4]]+[statistics.mean(d),statistics.stdev(d)/math.sqrt(len(d))])]==[float(row[k]) for k in ['naive_cost','policy_cost','oracle_cost','mean_delta','mc_se']]
print('all 256 trial rows and 8 summaries match, exact model-based mean paired difference',sum(exact)/len(exact))
```

### P03

```python
import csv,gzip,random,sys,math
from pathlib import Path
from fractions import Fraction
from collections import defaultdict
from decimal import Decimal
p=next(Path.cwd().glob('runge-*'))
root=p/'evidence/benchmark'
def read(n):return list(csv.DictReader((root/n).open()))
def key(r):return (int(r['n']),r['layout'],r['method'],r['function'])
profiles=defaultdict(list)
with gzip.open(root/'profiles.csv.gz','rt') as f:
    for r in csv.DictReader(f):
        x,y,yhat,err=map(float,[r[s] for s in ['x','truth','estimate','error']])
        assert abs(yhat-y)==err
        profiles[key(r)].append((x,err))
clean=read('clean.csv')
for r in clean:
    profile=profiles[key(r)]
    assert len(profile)==1001
    edge=max((z for z in profile if abs(z[0])>=.8),key=lambda z:z[1])
    assert (float(r['edge_x']),float(r['edge_max']))==edge
    assert [float(r[k]) for k in ['inner_max','global_max']]==[max(v for x,v in profile if abs(x)<.8),max(v for x,v in profile)]
samples=defaultdict(list)
for r in read('samples.csv'):
    n,seed=int(r['n']),int(r['seed'])
    assert float(r['noisy'])-float(r['clean'])==float(r['delta'])
    samples[n,r['layout'],r['function'],seed].append(float(r['delta']))
wit=read('witness.csv')
bounds={(int(r['n']),r['layout'],r['method']):float(r['edge_lambda']) for r in wit}
for r in wit:
    assert abs(float(r['decimal_attained'])/float(r['edge_lambda'])-1)<1e-13
for r in read('noise.csv'):
    n,l,m,f=key(r);seed=int(r['seed'])
    norm=max(map(abs,samples[n,l,f,seed]));assert norm==float(r['input_norm'])
    gain=float(r['edge_response'])/norm
    assert gain==float(r['edge_gain']) and gain<=bounds[n,l,m]*(1+1e-14)
print('clean, profile, noise, witnesses:',len(clean),sum(map(len,profiles.values())),len(read('noise.csv')),len(wit))
print('primary grid hypothesis',[(r['n'],r['method'],r['edge_max']) for r in clean if r['n'] in ('17','33') and r['layout']=='uniform' and r['function']=='runge'])
sys.path.insert(0,str(p));from interpolation import nodes,make_basis,decimal_reference
xs=nodes('uniform',49); x=-.99; row=make_basis(xs,'fh',46)(x); signs=[1. if v>=0 else -1. for v in row]
ref=float(decimal_reference(xs,signs,x,'fh',46)); v=math.fsum(map(abs,row));print('custom high-d',v,ref,abs(v/ref-1))
for grid in [33,65,1001]:
    xs=nodes('uniform',33);fn=lambda x:1/(1+25*x*x);b=make_basis(xs,'polynomial');ys=list(map(fn,xs));pgrid=[(2*i-grid+1)/(grid-1) for i in range(grid)]
    print('N=33 uniform polynomial edge Runge',grid,max(abs(math.fsum(a*y for a,y in zip(b(x),ys))-fn(x)) for x in pgrid if abs(x)>=.8))
```

### P04

```python
from collections import Counter,defaultdict
from itertools import combinations_with_replacement,combinations,product
from fractions import Fraction as F
from math import gcd
from pathlib import Path
import json,subprocess,tempfile,csv
p=next(Path.cwd().glob('seat-*'));data=json.loads((p/'evidence/study.json').read_text())
def ham(p,h):
    tot=sum(p); floors=[x*h//tot for x in p];extra=h-sum(floors);best=-1;out=[]
    for inds in combinations(range(len(p)),extra):
        score=sum(h*p[i]%tot for i in inds)
        if score>best:out=[];best=score
        if score==best:out.append(tuple(v+(i in inds) for i,v in enumerate(floors)))
    return out
def loses(a,b):return int(any(x>y for x,y in zip(a,b)))
totals=defaultdict(Counter);minimum=None;vcount=Counter()
keys=['pairs','eligible','excluded','hamilton_losses','fixed_index_losses_all','certain_losses_all','possible_losses_all','reverse_index_losses_all']
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/'rows.csv'
    subprocess.run(['python',str(p/'seat.py'),'study','--rows',str(path)],check=True,stdout=subprocess.DEVNULL)
    rows={(tuple(map(int,r['population'].split())),int(r['house'])):r for r in csv.DictReader(path.open())}
    for k in [3,4]:
        for pop in combinations_with_replacement(range(1,33),k):
            if sum(pop)>32 or gcd(*pop)>1:continue
            vcount[k]+=1
            band='low' if max(pop)<=2*min(pop) else 'high' if max(pop)>=4*min(pop) else 'middle'
            path2=[ham(pop,h) for h in range(1,32)]
            paths=[]
            for step in (1,2):
                claims=sorted((-F(v,1+step*j),i) for i,v in enumerate(pop) for j in range(31))[:31]
                allot=[0]*k; sequence=[tuple(allot)]
                for _,i in claims:
                    allot[i]+=1;sequence.append(tuple(allot))
                paths.append(sequence)
            for h,(left,right) in enumerate(zip(path2,path2[1:]),1):
                l=[loses(a,b) for a,b in product(left,right)];unique=int(len(l)==1)
                fields=[1,unique,1-unique,unique*l[0],l[0],min(l),max(l),l[-1]]
                if unique and l[0]:
                    key=sum(pop),k,h,pop
                    minimum=key if minimum is None else min(minimum,key)
                row=rows.pop((pop,h))
                assert list(map(int,(row[f] for f in keys[:-1])))==fields[:-1] and row['band']==band
                for j,m in enumerate(('jefferson','webster')):
                    assert int(row[m+'_losses'])==unique*loses(paths[j][h],paths[j][h+1])
                totals[k,band].update(dict(zip(keys,fields)))
    assert not rows
for (k,b),counts in totals.items():
    assert all(counts[f]==data['by_groups'][str(k)][b][f] for f in keys[:-1])
print('all 82920 rows independently checked',vcount,'minimum',minimum)
for b in ['low','middle','high']:
 print(b,sum(totals[k,b]['reverse_index_losses_all'] for k in [3,4]),'/',data['bands'][b]['pairs'],'reverse-index losses')
```
