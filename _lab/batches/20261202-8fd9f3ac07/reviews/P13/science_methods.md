# P13 · 加权使能、搜索截断和见证复核

独立评审人 `/root/science_methods`，Python 3.12.14。审查版本 `b687aaba9d67d434d27a59e809df3dcbaaa17a1d`。在 `git archive` 导出的独立快照中执行。

**V1 结论。** 加权使能、净变化后的硬容量检查、截断判定和生成见证的最短性通过独立复核。状态上限或深度上限只阻止尚未纳入的新标识；节点的死锁性质取决于所有变迁的局部使能，而完整性取决于全部已达标识对后继是否闭合。一个完整图的 `absent` 和一个截断图的 `unknown` 具有不同含义。

独立按“先逐项扣除 take、再逐项加入 put、最后检查容量”计算后继，从输入模型的初始标识逐层扩张获得完整距离。其中包括三个发布模型、一个权重及输入输出库所重叠的专用模型、40 个固定种子的有限容量模型。每网查询两个目标，对每个目标分别使用完整预算、单状态、深度零和两个混合预算，合计 440 次搜索。逐边核对、核对每一节点的深度、实际使能、遗漏数及闭合，重放所有正见证。880 个“目标/死锁”判定中 274 项找到、229 项不存在、377 项未知，全部相符。274 项正见证的步数全部等于完整空间的最短距离。

**M1 · 中优先级，负责人 P13。** `replay` 对报告中的路径和终态做了独立检查。正见证可达与该路径最短之间存在可展示的差别。对原封未动的锁模型及查询，仅把两步见证替换为四步 `a_get_x → a_finish → a_get_x → b_get_y`，同步写入正确中间标识，命令返回 0 并显示“重放通过 · 4 步”。生成器仍正确地返回最短 2 步。现有 README 已说明最短性来自生成器。建议在下一版将此反例加入回归，并在重放输出明确其验证的是可达与终态；如提供最短性审计，可在独立的有界深度层上核查不存在更短见证。此项属于正证书的验证范围，未发现 V1 生成器对原图给出错误最短距离。

## 教学与工具参照

TUM 习题 2.2 的两机缓冲生产系统和 2.3(b) 的加权可达图，与教材定位一致。SDU DM840 的资料提供了查找死锁和记录触发证据的练习场景。[TUM 练习](https://teaching.model.in.tum.de/2021ss/petri/ss2020exercises/ex02.pdf) · [SDU 练习](https://www.imada.sdu.dk/u/daniel/DM840-2016/WeeklyNotes/UEpetri.pdf)

独立访问三个官方页面。TINA 的 `-R` 生成无时间标识可达图；LoLA 支持将网和性质分别输入，并在部分查询提供见证或反例路径；TAPAAL 同时说明 P/T 网、模拟器、可达验证以及给定令牌上限时的欠近似。P13 使用全部标识数与深度作搜索预算；TAPAAL 的令牌数属于另一种界限。文档对三项工具的对照有明确对应，实际测试使用独立构造的状态关系。[TINA 手册](https://projects.laas.fr/tina/manuals/tina.html) · [LoLA 官方说明](https://theo.informatik.uni-rostock.de/en/theo-forschung/tools/lola/) · [TAPAAL 功能](https://www.tapaal.net/features/)

## 复现命令与结果

从项目目录运行 `python3 -Bm unittest discover -s tests -v`，9/9 项通过。运行 `python3 -Bm tokenreach explore examples/locks.json --json /tmp/locks-report.json --dot /tmp/locks.dot`，导出的 JSON 与归档逐字节一致。再执行 `python3 -Bm tokenreach replay /tmp/locks-report.json`，重放通过两步最短死锁。执行 `python3 -B workload.py`，6、9、12 工位依次有 64、512、4096 个状态，384、4608、49152 条边，到全翻转的最短步数依次是 6、9、12。壁钟时间受环境影响。

以下独立判据可从项目目录由 `python3 -B` 执行。仅 `Net.load` 和 `explore` 是受测对象；完整关系、独立距离和逐步见证均直接按输入 JSON 另算。

~~~python
import json,random,subprocess,sys
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path.cwd()))
from tokenreach.model import Net
from tokenreach.search import explore
def moved(model,state,t):
    places=model['places']; caps=model.get('capacity',{})
    spent=tuple(v-t['take'].get(p,0) for p,v in zip(places,state))
    after=tuple(v+t['put'].get(p,0) for p,v in zip(places,spent))
    return after if min(spent)>=0 and all(p not in caps or v<=caps[p] for p,v in zip(places,after)) else None
def arcs(model,state):
    out=[]
    for t in model['transitions']:
        nxt=moved(model,state,t)
        if nxt is not None: out.append((t['id'],nxt))
    return out
def independent(model):
    initial=tuple(model['initial'].get(p,0) for p in model['places'])
    d={initial:0}; layer={initial}
    while layer:
        nxt={dest for state in layer for _,dest in arcs(model,state)}-d.keys()
        d.update(dict.fromkeys(nxt,1+d[next(iter(layer))])); layer=nxt
        assert len(d)<=500
    return d
models=[json.loads(p.read_text()) for p in sorted(Path('examples').glob('*.json'))]
models+= [{'places':['a','b'],'initial':{'a':2,'b':1},'capacity':{'a':3,'b':2},'transitions':[
{'id':'trade','take':{'a':2,'b':1},'put':{'a':1,'b':2}},
{'id':'double','take':{'a':1,'b':2},'put':{'a':3}},
{'id':'overshoot','take':{'a':1},'put':{'a':3}},
{'id':'recycle','take':{'a':3},'put':{'a':3}}]}]
rng=random.Random(960)
for _ in range(40):
    places=['x','y'];caps={p:rng.randrange(1,4) for p in places}
    ts=[]
    for i in range(5):
        before,after=[{p:rng.choice([1,2,3]) for p in places if rng.random()<0.35} for _ in range(2)]
        ts.append({'id':'t'+str(i),'take':before,'put':after})
    models.append(dict(places=places,capacity=caps,initial={p:rng.randrange(caps[p]+1) for p in places},transitions=ts))
counts=Counter()
for model in models:
    dist=independent(model); P=model['places']; cap=model.get('capacity',{})
    furthest=max(dist,key=dist.get); zero=tuple(0 for _ in P)
    for target in (furthest,zero):
      for states,depth in [(10000,None),(1,None),(2,1),(20,0),(3,2)]:
        doc=explore(Net.load(model),target=dict(zip(P,target)),max_states=states,max_depth=depth)
        counts['queries']+=1; nodes=[tuple(n['marking']) for n in doc['nodes']]; included=set(nodes)
        assert doc['complete']==(included==dist.keys())
        expected_edges={(m,t,z) for m in nodes for t,z in arcs(model,m) if z in included}
        assert expected_edges=={(nodes[e['from']],e['via'],nodes[e['to']]) for e in doc['edges']}
        dead=[d for m,d in dist.items() if not arcs(model,m)]
        for i,n in enumerate(doc['nodes']):
            choices=arcs(model,nodes[i])
            assert n['depth']==dist[nodes[i]] and n['deadlock']==(not choices)
            assert sum(n['omitted'].values())==sum(z not in included for _,z in choices)
        for kind in ('deadlock','target'):
            rec=doc[kind]; shortest=dist.get(target) if kind=='target' else min(dead,default=None)
            observable=(target in included) if kind=='target' else any(not arcs(model,m) for m in included)
            verdict='found' if observable else 'absent' if doc['complete'] else 'unknown'
            assert rec['verdict']==verdict;counts[verdict]+=1
            if observable:
                w=rec['witness']; trace=[tuple(model['initial'].get(p,0) for p in P)]
                for t in w['steps']: trace.append(dict(arcs(model,trace[-1]))[t])
                assert trace==list(map(tuple,w['markings'])) and len(trace)-1==shortest
                assert (trace[-1]==target if kind=='target' else not arcs(model,trace[-1]))
print('models',len(models),'checks',dict(counts))
r=json.loads(Path('evidence/locks-report.json').read_text()); lock=r['model']
trace=[tuple(lock['initial'].get(p,0) for p in lock['places'])]
steps=['a_get_x','a_finish','a_get_x','b_get_y']
for t in steps: trace.append(dict(arcs(lock,trace[-1]))[t])
r['deadlock']['witness']={'steps':steps,'markings':trace}
import tempfile
with tempfile.NamedTemporaryFile(mode='w+',suffix='.json') as out:
    json.dump(r,out);out.flush()
    ret=subprocess.run([sys.executable,'-B','-m','tokenreach','replay',out.name],capture_output=True,text=True)
    assert ret.returncode==0;print(ret.stdout.splitlines()[0])
~~~

签署 `/root/science_methods`，2026-12-02 UTC。

## V3 最终方法复核

**通过，M1 已关闭。** 复核提交 `e39616d2b4327d47c879c55eba9f01e71fad7d70`。从该提交的 Git 归档执行 `python3 -Bm unittest discover -s tests -q`，14 项通过。再执行本报告的 V1 独立脚本，新增的 sorter 示例也纳入，45 个模型、450 次预算与目标组合、900 项性质判定全部一致。

**最短性与预算。** 两步原始锁例执行 `python3 -Bm tokenreach replay evidence/locks-report.json --shortest` 返回 0，审计上限设为 1 则返回 3 并指出最短性未知。把可行路径替换为前述四步绕行，分别按死锁、精确目标重放，普通模式均确认路径与终态合法。审计模式均返回 2 并报告两步替代见证，上限为 1 时均返回 3。由此确认预算耗尽与发现反例的命令结果清楚区分。

**吸引域与见证。** 独立列举三状态的全部 512 个有向关系（含自环），用一个令牌的位置表示状态。每个关系设五种状态与深度预算，从每个已纳入标识出发枚举简单路径，直接按原关系检查真实死锁、可重复状态和通往未纳入后继的边。4,096 项起点分类中，580 项必然死锁、1,844 项安全、1,496 项未知、176 项可避免死锁。1,536 项起点位于截断图中，其中 8 项同时具有两种见证，仍然可证为可避免死锁。逐变迁与逐标识重放 764 份死锁路径和 3,004 份非空循环见证，所有循环均回到声明的入口。

运行 `python3 -Bm tokenreach basin examples/sorter.json --json /tmp/sorter.json` 逐字节重现归档，`check-basin` 接受完整与一层截断的原始报告。分别改写边标签、循环动作、前缀标签、循环末标识、死锁路径、区域分类或闭合性，以及清空循环动作，八项单独变更均被拒绝。结论针对无公平调度假设的有限显式报告。证书以报告内声明的输入模型为准。以下是本次附加核验代码，在项目根目录用 Python 3.12.14 运行。

```python
import copy,itertools,json,subprocess,sys,tempfile
from collections import Counter
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from tokenreach.model import Net,Invalid
from tokenreach.basin import build_basin,check_basin
def cli(*args):
    return subprocess.run([sys.executable,'-Bm','tokenreach',*map(str,args)],capture_output=True,text=True)
report=json.loads(Path('evidence/locks-report.json').read_text())
with tempfile.TemporaryDirectory() as tmp:
    f=Path(tmp)/'d.json'
    def invoke(doc,*args):
        f.write_text(json.dumps(doc)); return cli('replay',f,*args)
    states=[n['marking'] for n in report['nodes']]
    genuine=invoke(report,'--shortest'); assert genuine.returncode==0 and '已证最短' in genuine.stdout
    limited=invoke(report,'--shortest','--max-states',1); assert limited.returncode==3
    for kind in ['deadlock','target']:
        mod=copy.deepcopy(report); mod['query']['target']={'a_wait':1,'b_wait':1}
        if kind=='target': mod['target']=copy.deepcopy(mod['deadlock'])
        mod[kind]['witness']={'steps':['a_get_x','a_finish','a_get_x','b_get_y'],'markings':[states[i] for i in (0,1,0,1,3)]}
        assert invoke(mod,'--kind',kind).returncode==0
        short=invoke(mod,'--kind',kind,'--shortest'); assert short.returncode==2 and '更短见证 2 步' in short.stdout
        assert invoke(mod,'--kind',kind,'--shortest','--max-states',1).returncode==3
    raw=json.loads(Path('evidence/sorter-basin.json').read_text())
    for path,val in [(('edges',0,'via'),'recirculate'),(('analysis','avoid_lasso','cycle','steps'),[]),
                     (('analysis','avoid_lasso','cycle','steps'),['feed_line']),
                     (('analysis','avoid_lasso','cycle','markings',-1),[0,0,1,0]),
                     (('analysis','avoid_lasso','prefix','steps'),['feed_jam']),
                     (('analysis','deadlock_path','steps'),['feed_jam','recirculate']),
                     (('analysis','states',2,'class'),'safe')]:
        mod=copy.deepcopy(raw); node=mod
        for k in path[:-1]: node=node[k]
        node[path[-1]]=val;f.write_text(json.dumps(mod));assert cli('check-basin',f).returncode==2
    cut=Path(tmp)/'cut.json'
    assert cli('basin','examples/sorter.json','--max-depth',1,'--json',cut).returncode==0
    assert cli('check-basin',cut).returncode==0
    cutdoc=json.loads(cut.read_text())
    assert [s['class'] for s in cutdoc['analysis']['states']]==['unknown','safe','unknown']
    cutdoc['complete']=True;cut.write_text(json.dumps(cutdoc));assert cli('check-basin',cut).returncode==2
counts=Counter();cats=Counter()
for mask in range(1<<9):
    edges={(u,v) for u,v in itertools.product(range(3),repeat=2) if mask>>(u*3+v)&1}
    order=sorted(edges,reverse=bool(mask&2))
    names=['A','B','C']
    rules=[{'id':f'{i}.{j}','take':{names[i]:1},'put':{names[j]:1}} for i,j in order]
    model={'places':names,'initial':{'A':1},'transitions':rules}
    net=Net.load(model)
    # Full transition relation is the mask itself. Enumerate all simple paths;
    # first repetition proves an infinite path even when another branch deadlocks.
    for cap,depth in [(1,None),(2,None),(3,0),(3,1),(3,None)]:
        base=build_basin(net,max_states=cap,max_depth=depth)
        ids=[n['marking'].index(1) for n in base['nodes']]; known=set(ids)
        for at,start in enumerate(ids):
            doc=base if at==0 else build_basin(net,max_states=cap,max_depth=depth,at=at)
            check_basin(doc)
            dead=cycle=cut=False
            def visit(here,visited):
                choices={v for u,v in edges if u==here}
                facts=[not choices,False,False]
                for dest in choices:
                    if dest not in known: facts[2]=True
                    elif dest in visited: facts[1]=True
                    else: facts=[x or y for x,y in zip(facts,visit(dest,visited|{dest}))]
                return facts
            dead,cycle,cut=visit(start,{start})
            cat='escapable' if dead and cycle else 'unknown' if cut else 'inevitable' if dead else 'safe'
            actual=doc['analysis'];expect={'class':cat,'can_deadlock':True if dead else None if cut else False,'can_run_forever':True if cycle else None if cut else False,'can_reach_cut':cut}
            assert actual['states'][at]==expect
            def walk(w,begin):
                x=begin
                assert w['markings'][0]==[int(i==x) for i in range(3)]
                for label,m in zip(w['steps'],w['markings'][1:],strict=True):
                    a,b=map(int,label.split('.'));assert (a,b) in edges and a==x and b in known
                    x=b;assert m==[int(i==x) for i in range(3)]
                return x
            w=actual['deadlock_path']; lasso=actual['avoid_lasso']
            assert (w is not None)==dead and (lasso is not None)==cycle
            if w is not None:
                endpoint=walk(w,start); assert not any(a==endpoint for a,b in edges)
            if lasso:
                entry=walk(lasso['prefix'],start); loop=lasso['cycle']
                assert loop['steps'] and walk(loop,entry)==entry
                counts['lassos']+=1
            if dead: counts['terminal_paths']+=1
            counts['selected']+=1;cats[cat]+=1
            if not doc['complete']:
                counts['partial_selected']+=1
                if cat=='escapable':counts['partial_proved_escapable']+=1
print(dict(counts),dict(cats))
```

最终签署 `/root/science_methods`，2026-12-02 UTC。
