import json, subprocess, sys
from pathlib import Path
root = Path(sys.argv[1])
cli = [sys.executable,'-B',str(root/'binder.py')]
def call(*args, expected=0):
    p = subprocess.run(cli+list(args),text=True,capture_output=True)
    assert p.returncode == expected,(args,p.returncode,p.stderr)
    return p.stdout if not expected else p.stderr or p.stdout

def trace(source, strategy='outer', budget=30):
    return json.loads(call('trace',source,'--strategy',strategy,'--steps',str(budget),'--json'))
for strategy in ('outer','inner'):
    exponent='(λf x.f (f x)) (λg y.g (g (g y)))'
    r=trace(exponent,strategy,100)
    nine='λs z.'+'s ('*9+'z'+')'*9
    assert r['status']=='normal_form' and 'alpha_equivalent' in call('alpha',r['frames'][-1]['term'],nine)
    print(strategy,'Church 3^2=9;',len(r['frames'])-1,'steps')
    t=trace('λa b.(λx.λw.x (w a)) (λz.b z v0)',strategy,1)
    got=t['frames'][-1]
    assert got['free']==['v0'] and 'alpha_equivalent' in call('alpha',got['term'],'λa b w.(λz.b z v0) (w a)')
    print(strategy,'cross-scope inner/outer references and fresh free v0 preserved:',got['indices'])
leaf='item'
while len(leaf)<3000: leaf='('+leaf+' '+leaf+')'
# Keep a boundary case with exactly 512 leaves (1,023 nodes); duplicating yields 2,047 nodes.
def balanced(n):
    return 'item' if n==1 else '('+balanced(n//2)+' '+balanced(n-n//2)+')'
for n,expected in ((512,'normal_form'), (513,'term_limit')):
    t=trace('(λx.x x) '+balanced(n),'outer',1)
    assert t['status']==expected
    print('copy',n,'leaves:',expected,'frames',len(t['frames']))
raw=(root/'evidence/capture.json').read_text()
path=Path(__file__).with_name('duplicate.json')
path.write_text(raw.replace('"status": "normal_form"','"status": "step_limit", "status": "normal_form"'))
r=subprocess.run(cli+['replay',str(path)],capture_output=True,text=True)
print('ambiguous duplicate status:',r.returncode,(r.stdout or r.stderr).splitlines()[-1]);
for n in (0,1):
    print('frame',n,call('replay',str(root/'evidence/capture.json'),'--step',str(n)).strip().splitlines()[-1])
