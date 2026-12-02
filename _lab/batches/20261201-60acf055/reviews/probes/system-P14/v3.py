from itertools import permutations, product
import json
import subprocess
import sys
from pathlib import Path

base=Path(sys.argv[1])
def run(d,*args,code=0):
    p=subprocess.run([sys.executable,'-B',str(base/'ledger.py'),'-','--format','json',*args],input=json.dumps(d),text=True,capture_output=True)
    assert p.returncode == code, (p.returncode,p.stderr)
    return json.loads(p.stdout) if p.stdout else p.stderr.strip()

variables=list('abcd')
case={'variables':variables,'left':'(a & b) | (!a & d)','right':'b & d | !a & !b','orders':list(permutations(variables))}
report=run(case)
probes=rows=0
for r in report['runs']:
    def output(v):
        a,b,c,d=[v[k] for k in variables]
        l=b if a else d
        right=(b and d) or (not a and not b)
        return l,right,l!=right
    order=r['order']
    nodes={i['id']:i for i in r['nodes']}
    def walk(root, ass):
        while root>1:
            node=nodes[root]
            root=node['high'] if ass[node['variable']] else node['low']
        return root
    full=[dict(zip(order,bits)) for bits in product((0,1),repeat=4)]
    for index,side in enumerate(('left','right','difference')):
        model=[walk(r['roots'][side]['id'],v) for v in full]
        assert model==[output(v)[index] for v in full]
        assert sum(model)==int(r['roots'][side]['models'])
        probes+=len(model)
    witness=next(v for v in full if output(v)[2])
    assert r['counterexample']['assignment']==witness
    assert (r['counterexample']['left'],r['counterexample']['right'])==output(witness)[:2]
    for node in nodes.values():
        level=node['level']
        local=order[level:]
        count=sum(walk(node['id'],dict(zip(local,bits))) for bits in product((0,1),repeat=len(local)))
        assert int(node['suffix_models'])==count
        rows+=1
print(f"24 orders: {probes} independent root truth values, {rows} node suffix counts, 24 total counterexamples pass")
large={'variables':['q'+str(i) for i in range(4096)],'left':'q2048','right':'0'}
r=run(large)['runs'][0]
assert int(r['roots']['left']['models'])==2**4095
assert list(r['counterexample']['assignment'].values()).count(True)==1
print('4096-variable universe: middle variable has 2^4095 models, one required true witness bit')
deep={'variables':['x'],'left':'!'*501+'('*2000+'x'+')'*2000,'right':'!x'}
assert run(deep)['runs'][0]['equivalent']
print('501 negations and 2000 nested parentheses: equivalent to !x')
cap=run(case,'--max-cache','1',code=3)['runs']
assert all(r['status']=='resource_limit' and 'counterexample' not in r and 'equivalent' not in r for r in cap)
print('cache limit 1: 24 resource-limit outcomes, no false counterexamples')
valid={'variables':['x','y'],'left':'x','right':'y'}
assert run(valid,'--order',' y , x ')['runs'][0]['order']==['y','x']
for bad in ('x,','x, x','x,,y','x,y,z'):
    assert run(valid,'--order',bad,code=2)
print('S1 comma whitespace and malformed permutation regression passed')
from copy import deepcopy
from hashlib import sha256
import re
tmp=Path(__file__).resolve().parent
archive=base.parent/'V1-P14'/'evidence/release-gate.report.json'
original=archive.read_bytes()
def replay(path,*args,code=0):
    o=subprocess.run([sys.executable,'-B',str(base/'replay.py'),str(path),*args],capture_output=True,text=True)
    assert o.returncode==code,(o.returncode,o.stderr)
    return o.stdout if code==0 else o.stderr
with_count=replay(archive,'--run','1','--count','difference')
assert 'L=0 R=1 XOR=1' in with_count and '= 4 models' in with_count
saved=json.loads(original)
assignment=tmp/'row.json'
for run_number in (1,2):
    for bits in product((False,True),repeat=4):
        row=dict(zip(('logged','signed','waiver','complete'),bits))
        l=row['complete'] and (row['signed'] or row['waiver'])
        r=(row['complete'] and row['signed']) or row['waiver']
        assignment.write_text(json.dumps(row))
        actual=replay(archive,'--run',str(run_number),'--assignment',str(assignment))
        for side,want in [('left',l),('right',r),('difference',l!=r)]:
            route=next(line for line in actual.splitlines() if side+' path: ' in line)
            assert route.endswith(' '+str(int(want))),route
            for name,v in re.findall(r'\[(\w+)=(\d)\]',route):
                assert row[name]==bool(int(v))
print('S2 original V1 archive reopens; 96 graph paths across 32 chosen assignments match manual source rules')
corrupted=tmp/'damaged.json'
for path,value in [(('runs',1,'nodes',0,'high'),999),(('runs',0,'counterexample','assignment','waiver'),False),
                   (('runs',1,'cache_entries'),False),(('runs',1,'roots','left','models'),'06')]:
    obj=deepcopy(saved)
    parent=obj
    for key in path[:-1]: parent=parent[key]
    parent[path[-1]]=value
    corrupted.write_text(json.dumps(obj))
    err=replay(corrupted,'--run','1',code=2)
    assert str(path[-1]) in err
corrupted.write_text(original.decode().replace('"suffix_models":','"suffix_models":"900", "suffix_models":',1))
assert 'duplicate' in replay(corrupted,code=2)
assert archive.read_bytes()==original
print('corruption: forged hidden-run edge, witness assignment, cache type, model count, duplicate nested key rejected; archive intact')
