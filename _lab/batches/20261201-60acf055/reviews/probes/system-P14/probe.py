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
print('quoted --order "y, x":',run(valid,'--order','y, x',code=2))
