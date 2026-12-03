# P04 独立复现、反例与跨条件检验

**题目**　按个体子集核对生态边际

作者为 /root/p04，独立评审为 /root/replicate。评审未参与实现或读取另两项评审意见。基线提交为 `271605ea1505f4102597da5de1ffa6039adf0300`，本次核验仅限 `margin-witness--cee797--p04` 目录。验收目标取自项目 brief.json 的 hypothesis、baseline、test 与 README 的实际结论。核查范围为 margin_witness.py、examples/{release,release_map,two_districts}.csv、evidence/{census-cases.csv.gz,census.csv,release.json,two_districts.json}。

**验收结论：通过。** 以实际个人编号 0…N−1 中的前 A 人组成 A 组，枚举每个 Y 人参与子集，直接计算其中 A 组人数。对各区组合、合并分区两种发布粒度，独立重建可达格点。逐案验证 19,321 行压缩原始记录中的计数、端点、精细和合并符号及两点 OLS。全量格点的包含关系成立，36 行聚合计数吻合，包括 43,681 个精细表、10,608 个严格扩张、6,204 个失去唯一符号、9,188 个跨零但不可达零、9,080 个斜率在闭区间外。两份命令行样例 JSON 均逐字节复现。

**独立反例。** 构造四区 (N,A,Y)=(3,1,0),(7,6,5),(4,4,3),(2,0,2)，前两区合并，另两区单列。区域名有逗号，输入包含中文及 UTF-8 BOM。细粒度仅 2/55、18/55 两值；合并后四个值 −30/55、−14/55、2/55、18/55，宽度增加 32/55。合并使正负均可达，零仍不可达，体现闭区间与整数格点的差别。再交换 A、B 标签，验证上下界互换取负、回归斜率反号；两种输入各个端点四格表均逐人计数一致。小表普查范围是两个分区且人数各不超过 6，额外四区个案验证非对称人数和不完全合并。本次证据适用于无噪声的二元公开边际。未见需修正的结果。

**实跑命令。** 在临时目录设置 SRC 为冻结项目绝对路径。程序与比较命令退出码均为 0。最后一个脚本实际调用 CLI 两次产生独立四区样本。

```sh
export SRC=/tmp/ember-audits/271605ea1505f4102597da5de1ffa6039adf0300/margin-witness--cee797--p04
python3 -B "$SRC/margin_witness.py" "$SRC/examples/release.csv" --merge "$SRC/examples/release_map.csv" --json > release.json
cmp "$SRC/evidence/release.json" release.json
python3 -B "$SRC/margin_witness.py" "$SRC/examples/two_districts.csv" --json > two.json
cmp "$SRC/evidence/two_districts.json" two.json
python3 -B p04.py
```

## 可保存为 p04.py 的独立复验程序

程序只读取冻结数据，在运行时的临时工作目录中产生另选输入的文件。复验新提交时将 SRC 指向该版本的项目目录。

```python
from pathlib import Path
import csv,json,gzip,itertools,subprocess
from functools import lru_cache
from fractions import Fraction as F
from collections import Counter,defaultdict
import os
root=Path(os.environ['SRC'])
@lru_cache(None)
def xs(n,a,y):
    return {sum(seat<a for seat in selected) for selected in itertools.combinations(range(n),y)}
def stats(d):
    n,a,y=map(sum,zip(*d));b=n-a; parts=[xs(*row) for row in d]; options=[sum(v) for v in itertools.product(*parts)]
    values={F(v,a)-F(y-v,b) for v in options} if a and b else set()
    return set(options),values,len(options)
def signs(s):return ','.join(label for label,sig in [('negative',-1),('zero',0),('positive',1)] if any((v>0)-(v<0)==sig for v in s))
keys=set();by=defaultdict(Counter)
with gzip.open(root/'evidence/census-cases.csv.gz','rt') as f:
    for r in csv.DictReader(f):
        d=tuple(tuple(int(r[k+str(j)]) for k in ('N','A','Y')) for j in (1,2))
        assert d not in keys;keys.add(d)
        n,a,y=map(sum,zip(*d))
        c=by[(d[0][0],d[1][0])]; c['cases']+=1
        for fine,rows in [('fine',d),('pool',[(n,a,y)])]:
            x,v,k=stats(rows)
            assert [min(x),max(x),k]==[int(r[fine+f]) for f in ('_min_x','_max_x','_tables')]
            assert signs(v)==r[fine+'_signs']
            assert ([str(min(v)),str(max(v))] if v else ['',''])==[r[fine+f] for f in ('_min_gap','_max_gap')]
            if fine=='fine': c['fine_tables']+=k; original=v
            else:pool=v
        assert original<=pool
        (n1,a1,y1),(n2,a2,y2)=d; dx=F(a2,n2)-F(a1,n1)
        ols=(F(y2,n2)-F(y1,n1))/dx if dx else None
        assert ('' if ols is None else str(ols))==r['fine_OLS']
        if not original: c['undefined_contrast']+=1; continue
        c['strict_expansion']+=(original!=pool)
        c['unique_sign_lost']+=(',' not in signs(original) and ',' in signs(pool))
        c['crosses_without_zero']+=min(original)<0<max(original) and 0 not in original
        c['undefined_OLS']+=ols is None
        if ols is not None:
            c['OLS_outside_bounds']+=not min(original)<=ols<=max(original)
            c['positive_OLS_negative_feasible']+=ols>0 and min(original)<0
for row in csv.DictReader((root/'evidence/census.csv').open()):
    local=by[(int(row['N1']),int(row['N2']))]
    assert all(local[k]==int(v) for k,v in row.items() if k not in ('N1','N2'))
assert len(keys)==sum((n+1)**2 for n in range(1,7))**2
print('individual-subset census',len(keys),'aggregate',sum(by.values(),Counter()))
def custom(d):
    names=['旧,区','南','北','郊']; groups=['甲','甲','乙','丙']
    with open('custom04.csv','w',encoding='utf-8-sig') as f:
        writer=csv.writer(f);writer.writerow(['Y','district','A','N'])
        for name,(n,a,y) in zip(names,d):writer.writerow([y,name,a,n])
    with open('group04.csv','w') as f:
        writer=csv.writer(f);writer.writerow(['district','group']);writer.writerows(zip(names,groups))
    raw=subprocess.check_output(['python3','-B',root/'margin_witness.py','custom04.csv','--merge','group04.csv','--json'])
    record=json.loads(raw)
    rd=[tuple(map(sum,zip(d[0],d[1]))),d[2],d[3]]
    for s,rows in [('fine',d),('released',rd)]:
        _,vals,_=stats(rows);report=record[s]['contrast'];lower,upper=map(F,(report['lower'],report['upper']))
        assert vals=={lower+i*F(report['step']) for i in range(report['count'])} and max(vals)==upper
        for key,endpoint in [('lower_witness',lower),('upper_witness',upper)]:
            xx=yy=aa=bb=0
            for (n,a,y),cells in zip(rows,record[s][key]):
                x,an,by,bn=[cells[k] for k in ('A_yes','A_no','B_yes','B_no')]
                assert min(x,an,by,bn)>=0 and (x+an+by+bn,x+an,x+by)==(n,a,y)
                xx+=x; yy+=by;aa+=a;bb+=n-a
            assert F(xx,aa)-F(yy,bb)==endpoint
        print(s,lower,upper,signs(vals),report['count'])
    return record
d=[(3,1,0),(7,6,5),(4,4,3),(2,0,2)]
a=custom(d);other=custom([(n,n-a,y) for n,a,y in d])
for s in ('fine','released'):
    assert F(a[s]['contrast']['lower'])==-F(other[s]['contrast']['upper'])
    assert F(a[s]['regression']['slope'])==-F(other[s]['regression']['slope'])
print('group swap, release increment',a['width_increase'])
```

## V3 终审追加

冻结提交 `f65563019bc9230d0f401cba9372d54b704205eb`。原作者与评审身份同上。以下复核针对本版的算法、运行入口和实际导出。

**复核通过，原四区反例已关闭。** 重跑 skip_zero.csv 的目标零查询。细区为界外，合并后为格点间不可达；零左右最近值确为 −14/55、2/55。另将 weight_flip.csv 的三个区各复制一次或按人数复制，再分别解含截距的普通最小二乘方程，得到 −11/13 与 +1/2，与新入口的两种回归吻合。

**固定发布区数的方案选择通过。** 独立遍历向 K 个具名槽位的所有满射，然后按区名集合消去重复；对每个合并区分别试遍 A、B 参与人数并约束其和，构造可行差值全集。三个命名样例的 72 条原始划分记录全量吻合。另自选四区 (3,1,2)、(4,2,4)、(6,1,1)、(2,2,0)，逐一请求 K=1…4。对所有案例、所有 K，用实际 CLI 验证符号方案数、两类最优、并列数、不可行时空值、目标 1/12 的可达性及获选分组的端点四格见证。五区样例 K=2 的唯一最窄宽 7/24，允许正负；唯一保留负号的最窄宽 35/48。K=1 保号无解。研究范围限于没有额外邻接或保密约束的任意分区合并。没有剩余复现阻塞。

在新建临时目录中，将下列程序保存为 check-v3.py 后，用同一冻结快照复跑。

```sh
export SRC=/tmp/ember-audits/f65563019bc9230d0f401cba9372d54b704205eb/margin-witness--cee797--p04
python3 -B check-v3.py
```

```python
import csv,json,os,itertools,subprocess
from pathlib import Path
from fractions import Fraction as F
from functools import lru_cache
from collections import Counter
src=Path(os.environ['SRC']);read=lambda p:list(csv.DictReader(p.open()))
@lru_cache(None)
def pooled(rows):
    # Counts of all A and B subsets for each participation total, ignoring group labels.
    n,a,y=map(sum,zip(*rows));return {xa for xa,xb in itertools.product(range(a+1),range(n-a+1)) if xa+xb==y}
def form(rows,keys):
    chunks=[tuple(rows[j] for j in range(len(keys)) if keys[j]==k) for k in sorted(set(keys))]
    na,a,y=map(sum,zip(*rows));b=na-a
    return {F(sum(xx),a)-F(y-sum(xx),b) for xx in itertools.product(*map(pooled,chunks))}
def signs(v):return tuple(s for n,s in ((-1,'negative'),(0,'zero'),(1,'positive')) if any((x>0)-(x<0)==n for x in v))
def witness(row,gr):
    for label in ('lower','upper'):
        sa=sb=xa=xb=0
        for c in row[label+'_witness']:
            vals=[c[k] for k in ('A_yes','A_no','B_yes','B_no')];assert min(vals)>=0
            n,a,y=gr[c['district']];assert [sum(vals),sum(vals[:2]),vals[0]+vals[2]]==[n,a,y]
            sa+=a;sb+=n-a;xa+=vals[0];xb+=vals[2]
        assert str(F(xa,sa)-F(xb,sb))==row['contrast'][label]
raw=read(src/'evidence/v3/all-example-partitions.csv');nraw=0
for kind in ('decision','weight_flip','skip_zero','extra'):
    p=src/'examples'/(kind+'.csv')
    if kind=='extra':
        p=Path('extra.csv');p.write_text('district,N,A,Y\nH,3,1,2\nI,4,2,4\nJ,6,1,1\nK,2,2,0\n')
    parsed=sorted(read(p),key=lambda r:r['district']);names=[r['district'] for r in parsed];rows=[tuple(int(r[k]) for k in ('N','A','Y')) for r in parsed];n=len(rows)
    orig=form(rows,list(range(n)))
    for k in range(1,n+1):
        ans=json.loads(subprocess.check_output(['python3','-B',src/'margin_witness.py',p,'--plan',str(k),'--weights','--target=1/12','--json']))
        plans={}
        for labs in itertools.product(range(k),repeat=n):
            if len(set(labs))!=k:continue
            # Canonicalize by the sorted partitions of the actual input names.
            groups=tuple(sorted(tuple(sorted(names[i] for i in range(n) if labs[i]==x)) for x in range(k)))
            if groups not in plans:plans[groups]=form(rows,labs)
        assert len(plans)==ans['scanned_partitions']
        for row in (r for r in raw if r['example']==kind and int(r['K'])==k):
            parts=tuple(sorted(tuple(sorted(b.split('+'))) for b in row['blocks'].split('|')));vals=plans[parts];nraw+=1
            assert (min(vals),max(vals),len(vals),signs(vals))==(F(row['min_gap']),F(row['max_gap']),int(row['count']),tuple(row['signs'].split(',')))
        assert Counter(signs(v) for v in plans.values())=={tuple(r['signs']):r['partitions'] for r in ans['sign_counts']}
        for choice in ('narrowest','narrowest_preserving_signs'):
            eligible={g:v for g,v in plans.items() if choice=='narrowest' or signs(v)==signs(orig)}
            got=ans['choices'][choice]
            if not eligible:assert got is None;continue
            w=min(max(v)-min(v) for v in eligible.values());best={g for g,v in eligible.items() if max(v)-min(v)==w}
            mapping=got['grouping'];groups=tuple(sorted(tuple(sorted(i for i in names if mapping[i]==lab)) for lab in set(mapping.values())))
            assert groups in best and len(best)==got['optimal_partitions']
            vals=plans[groups];rel=got['released'];target=F(1,12);assert (target in vals)==rel['target']['attainable']
            merged={lab:tuple(map(sum,zip(*(rows[i] for i,z in enumerate(names) if mapping[z]==lab)))) for lab in set(mapping.values())}
            witness(rel,merged)
            if kind=='decision' and k==2:print(choice,'width',w,'ties',len(best),'signs',signs(vals))
print('all stored individual partition rows',nraw);assert nraw==len(raw)==72
p=src/'examples/skip_zero.csv';grp=src/'examples/skip_zero_map.csv'
r=json.loads(subprocess.check_output(['python3','-B',src/'margin_witness.py',p,'--merge',grp,'--weights','--target','0','--json']))
assert [r[z]['target']['reason'] for z in ('fine','released')]==['outside_bounds','off_lattice']
assert [r['released']['target'][k] for k in ('at_or_below','at_or_above')]==['-14/55','2/55']
print('original four-district counterexample closed:',r['released']['target'])
rows=read(src/'examples/weight_flip.csv')
pts=[(F(r['A'])/int(r['N']),F(r['Y'])/int(r['N']),int(r['N'])) for r in rows]
wf=json.loads(subprocess.check_output(['python3','-B',src/'margin_witness.py',src/'examples/weight_flip.csv','--weights','--json']))['fine']
for name in ('regression','population_regression'):
    # Replicate each point once per district or once per person and apply unweighted normal equations.
    xy=[(x,y) for x,y,n in pts for _ in range(n if name=='population_regression' else 1)]
    sx=sum(x for x,y in xy);sy=sum(y for x,y in xy);m=len(xy)
    slope=(m*sum(x*y for x,y in xy)-sx*sy)/(m*sum(x*x for x,y in xy)-sx*sx)
    assert str(slope)==wf[name]['slope'];print(name,slope)
```
