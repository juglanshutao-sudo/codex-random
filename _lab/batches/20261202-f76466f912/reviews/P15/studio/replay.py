"""Run in cycle-tempo project directory with Python 3.8+."""
import json, sys, subprocess
from itertools import product
from pathlib import Path
from fractions import Fraction
sys.path.insert(0, str(Path.cwd()))
from graph_model import parse_graph
from solver import solve
from proof import verify

def call(cmd, stdin=None):
    p=subprocess.run([sys.executable,*cmd],input=stdin,text=True,capture_output=True)
    return p.returncode, (p.stdout+p.stderr).strip()

# Directed triangle abc, alternative parallel a->b, shortcut b->a, c self loop.
ends=((0,1),(1,2),(2,0),(0,1),(1,0),(2,2))
for weights in product([-5,0,3], repeat=len(ends)):
    es=[dict(id=str(i), **{'from':str(a),'to':str(b),'weight':w}) for i,((a,b),w) in enumerate(zip(ends,weights))]
    g=parse_graph(dict(nodes=['0','1','2'],edges=es)); cert=solve(g)
    expected=max(Fraction(max(weights[0],weights[3])+weights[1]+weights[2],3),
                 Fraction(max(weights[0],weights[3])+weights[4],2), Fraction(weights[5]))
    assert Fraction(cert['mean']['numerator'],cert['mean']['denominator'])==expected
    verify(g,cert)
print('729 exhaustive weight vectors and independent analytic oracle passed')
path='examples/inspection-cell.json'
rc,out=call(['tempo.py','solve',path,'--json']); assert rc==0
cert=json.loads(out); assert Fraction(**cert['mean'])==Fraction(13,2)
print('Downloaded native proof agrees with supplied example',cert==json.load(open('examples/baseline.proof.json')))
valid=call(['proof.py',path,'-'],json.dumps(cert)); assert valid[0]==0; print(*valid)
for label,patch in [('shift',None),('invalid noncycle upper bound',None),('broken witness',None),('incorrect fraction',None)]:
 c=json.loads(out)
 if label=='shift': c['potential']={k:v-1234 for k,v in c['potential'].items()}
 if label=='invalid noncycle upper bound': c['potential']['press']=-50
 if label=='broken witness': c['cycle']=['acquire']
 if label=='incorrect fraction': c['mean']['denominator']=19
 rc,msg=call(['proof.py',path,'-'],json.dumps(c)); assert rc==(0 if label=='shift' else 2)
 print(label,rc,msg)
# Every submitted decimal integer has 4299 digits. The solver's valid cycle total needs 4301 digits.
M=int('9'*4299)
def huge():
 n=12
 return {'nodes':list(map(str,range(n))),'edges':[{'id':str(i),'from':str(i),'to':str((i+1)%n),'weight':M if i else M-1} for i in range(n)]}
rc,out=call(['tempo.py','solve','-','--json'],json.dumps(huge()))
print('large-weight ring exit=',rc,'error=',out[:205])
