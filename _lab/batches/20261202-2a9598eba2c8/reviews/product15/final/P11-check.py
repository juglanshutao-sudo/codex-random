import json,sys,itertools
from fractions import Fraction as F
from common import HERE,ROOT,run,tempfile,Path
project=next(ROOT.glob('divide-*'))
def cli(*args,code=0):return run([sys.executable,'-B','divide.py',*args],project,code)
def read(p):return json.loads(Path(p).read_text())
def put(p,x):p.write_text(json.dumps(x,ensure_ascii=False))
def swap(x):
    return {**x,'parties':x['parties'][::-1],'items':[{**row,'points':row['points'][::-1]} for row in x['items'][::-1]]}
def optimum(values):
    # Enumerate intersections of the equal-utility plane with all cube edges.
    result=[]
    for split in range(len(values)):
        a,b=values[split]
        if a+b==0:continue
        for corners in itertools.product([0,1],repeat=len(values)-1):
            half=list(corners);half.insert(split,0)
            target=100-sum((u+v)*s for (u,v),s in zip(values,half))
            part=F(target,a+b)
            if 0<=part<=1:
                half[split]=part
                result.append(sum(u*s for (u,v),s in zip(values,half)))
    return max(result)
with tempfile.TemporaryDirectory() as tmp:
    t=Path(tmp)
    cli('sample',t/'original.json');cli('solve',t/'original.json','--out',t/'d1.json')
    cli('shift',t/'original.json','Bob','B','A','5','--out',t/'changed.json')
    put(t/'reordered.json',swap(read(t/'changed.json')))
    cli('solve',t/'reordered.json','--out',t/'d2.json')
    # Independent third-party basis; reverse both axes again on export.
    outside=read(t/'original.json')
    for row,pts in zip(outside['items'],[[25,45],[40,5],[35,50]]):row['points']=pts
    put(t/'outside.json',swap(outside))
    cli('compare',t/'d1.json',t/'d2.json','--basis',t/'outside.json','--out',t/'comparison.json')
    compare=read(t/'comparison.json')
    assess={r['basis']:r for r in compare['result']['assessments']}
    assert assess['before']['after'][0][0]=='517/8' and assess['after']['after'][0][0]=='261/4'
    assert assess['external']['after']==[['60','40'],['395/8','405/8']]
    cli('report',t/'comparison.json','--item','B')
    # Change a real asset name; recompute a valid but incompatible deed.
    modified=read(t/'changed.json');modified['items'][0]['name']='Different'
    put(t/'wrong-asset.json',modified);cli('solve',t/'wrong-asset.json','--out',t/'wrong-d.json')
    cli('compare',t/'d1.json',t/'wrong-d.json',code=2)
    orig=read(HERE.parent/'p11-external.json')
    fixed=[[12,19],[36,23],[41,47],[11,11]]
    basis={**orig,'items':[{**it,'points':val} for it,val in zip(orig['items'],fixed)]}
    put(t/'custom-basis.json',swap(basis))
    cli('scan',HERE.parent/'p11-external.json','南','灯架','胶带','--limit','12','--floor','11','--basis',t/'custom-basis.json','--out',t/'scan.json')
    scan=read(t/'scan.json');met=[]
    for i,row in enumerate(scan['result']['rows']):
        points=[it['points'][:] for it in orig['items']]
        points[3][1]-=i;points[2][1]+=i
        shares=[[F(v) for v in item] for item in row['shares']]
        assert all(sum(s)==1 for s in shares)
        best=optimum(points)
        own=[sum(q[j]*s[j] for q,s in zip(points,shares)) for j in (0,1)]
        assert own==[best,best] and F(row['declared_own'])==best
        external=[[sum(q[v]*s[h] for q,s in zip(fixed,shares)) for h in (0,1)] for v in (0,1)]
        assert external==[[F(x) for x in r] for r in row['matrix']]
        assert row['meets_floor']==(external[1][1]>=11)
        if row['meets_floor']:met.append(i)
    assert met==[10,11,12] and scan['result']['qualifying_ranges']==[[10,12]]
    print('13 original scan rows, independently optimal and both external valuation axes match; qualifying shifts',met)
    cli('report',t/'scan.json','--point','7')
    scan['result']['rows'][7]['matrix'][0][0]='999'
    put(t/'damaged.json',scan);cli('report',t/'damaged.json','--point','7',code=2)
print('PASS')
