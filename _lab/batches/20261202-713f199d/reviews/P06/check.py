"""Independent CLI review for P06. Pass the project directory as argument."""
import json
from pathlib import Path
import subprocess
import sys

p = Path(sys.argv[1]).resolve()


def run(*args, stdin=None):
    return subprocess.run([sys.executable, '-B', str(p/'desk.py'), *map(str,args)],
                          input=stdin, text=True, capture_output=True)


def prime(n):
    return all(n % x for x in range(2,int(n**.5)+1))


def char(x, p):
    r=pow(x,(p-1)//2,p)
    return -1 if r==p-1 else r


for q in (7,11,19,23,31,43,47,71,83,103,163,239,499,10007):
    assert prime(q) and q%4==3
    classno = -sum(i*char(i,q) for i in range(1,q))//q
    out = run('classes',-q)
    assert out.returncode==0, out.stderr
    forms = json.loads(out.stdout)
    assert len(forms['classes'])==forms['class_number']==classno
    print('Dirichlet',-q,classno)

for f in (2,3,5,7,11,13,19,31,61,101,109):
    # D=-7 has unit index 1. Kronecker(-7,2)=1.
    count = f-(1 if f==2 else char(-7,f))
    forms = json.loads(run('classes',-7*f*f).stdout)
    assert count==forms['class_number'], (f,count,forms)
    print('conductor',f,'D',-7*f*f,'h',count)

m=10**120
issued=run('reduce',1,2*m+1,m*m+m+6)
cert=json.loads(issued.stdout)
assert cert['reduced']==[1,1,6]
assert run('verify','-',stdin=issued.stdout).returncode==0
print('121-digit unimodular shear → [1,1,6], file and pipe handoff')
assert run('verify',p/'examples'/'reduction.json').returncode==0
assert run('classes',-10).returncode==2
assert run('verify','-',stdin='{"format":0}').returncode==2

example=(p/'examples'/'reduction.json').read_text()
# A document presenting two different originals is ambiguous across JSON readers.
duplicate='{"original":[1,1,1],'+example.lstrip()[1:]
for label,doc in [('contradictory duplicate original',duplicate),('non-JSON NaN',
        '{"extra":NaN,'+example.lstrip()[1:])]:
    got=run('verify','-',stdin=doc)
    print(label,'→ exit',got.returncode,got.stdout.strip(),got.stderr.splitlines()[-1] if got.stderr else '')
