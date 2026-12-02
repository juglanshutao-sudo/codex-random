"""Run with python -B audit.py PATH_TO_BRAID_PROJECT using only the standard library."""
import copy
import itertools
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

src = Path(sys.argv[1]).resolve()
artifacts = tempfile.TemporaryDirectory(prefix='braid-audit-')
base = Path(artifacts.name)
sys.path.insert(0, str(src))
import action
import finite

def mat(a,b):
    r,s,t,u=a
    k,l,m,n=b
    return r*k+s*m,r*l+s*n,t*k+u*m,t*l+u*n

crossings={1:(1,1,0,1), -1:(1,-1,0,1), 2:(1,0,-1,1), -2:(1,0,1,1)}
def ref3(word):
    a = (1,0,0,1)
    exp = 0
    for i in word:
        a=mat(a,crossings[i])
        exp += 1 if i > 0 else -1
    # PSL2/Z quotient; center detected by exponent sum.
    return exp, max(a,tuple(-k for k in a))

def independent_free(word, generator):
    image = [generator]
    for crossing in reversed(word):
        i=abs(crossing)
        positive = {i:[i,i+1,-i],i+1:[i]} if crossing>0 else {i:[i+1],i+1:[-(i+1),i,i+1]}
        out=[]
        for x in image:
            block=positive.get(abs(x),[abs(x)])
            for y in (block if x>0 else [-k for k in block[::-1]]):
                if out and out[-1]==-y:
                    out.pop()
                else:
                    out.append(y)
        image=out
    return tuple(image)

def point_table(ass, word):
    inv=[[list(p).index(k) for k in range(7)] for p in ass]
    def endpt(pt):
        for x in reversed(word):
            pt = (ass[x-1] if x>0 else inv[-x-1])[pt]
        return pt
    return tuple(map(endpt,range(7)))

table1={}
table2={}
tested=evals=0
for k in range(7):
    for w in itertools.product(crossings, repeat=k):
        ref=ref3(w)
        got=action.action(3,w)
        assert table1.setdefault(ref,got) == got
        assert table2.setdefault(got,ref) == ref
        tested+=1
        if k<6:
            ass = [[0,4,2,3,6,5,1],[3,5,4,0,2,1,6],[2,0,4,6,3,5,1]]
            final=finite.act(ass,w)
            assert tuple(final) == tuple(point_table(ass,independent_free(w,g)) for g in (1,2,3))
            evals+=3
print('B3 exhaustive length 0..6:', tested, 'words;',len(table1),'distinct classes; independent S7 generator tables:',evals)

def cli(*args):
    p=subprocess.run([sys.executable,'-B',str(src/'braid.py'),*args],encoding='utf-8',capture_output=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
    return p.returncode,p.stdout,p.stderr
def cmp(n,l,r,budget, compact=True):
    return cli('compare','--strands='+str(n),'--left='+' '.join(map(str,l)),'--right='+' '.join(map(str,r)),'--max-letters='+str(budget),'--json',*(['--compact'] if compact else []))
def check(rc,result):
    assert result[0]==rc,result
    return result[1]
def v(doc,*args,rc=2):
    q = base/'temp-proof.json'
    if isinstance(doc,str):
        q.write_text(doc)
    else:
        q.write_text(json.dumps(doc))
    return check(rc,cli('verify',str(q),*args))
def proof_cases(cert):
    s = lambda seq: ' '.join(map(str,seq))
    st,lt,rt = str(cert['strands']),s(cert['left']),s(cert['right'])
    args=('--expect-strands='+st,'--expect-left='+lt,'--expect-right='+rt)
    assert '验证通过' in v(cert,*args,rc=0)
    v(cert,args[0],args[1])
    v(cert,'--expect-strands='+str(cert['strands']+1),*args[1:])
    v(cert,args[0],'--expect-left='+s([1,-1]+cert['left']),args[2])
    v(cert,args[0],args[1],'--expect-right='+s([1,-1]+cert['right']))
    v('{"schema": "dup", '+json.dumps(cert)[1:])
    for name,val in [('generator',False),('generator',0),('strands',True),('left',[0]),('right',[True]),('schema','unknown')]:
        d=copy.deepcopy(cert); d[name]=val; v(d)
    for prop in cert:
        d=dict(cert); del d[prop]; v(d)
    d=dict(cert,other=True); v(d)
    for side in ('left','right'):
        d=copy.deepcopy(cert); key=side+('_values' if 'assignment' in d else '_image')
        ar=d[key]
        if 'assignment' in d:
            ar[-1][0],ar[-1][1] = ar[-1][1],ar[-1][0]
        else:
            ar.append(1)
        v(d)
    if 'assignment' in cert:
        d=copy.deepcopy(cert); d['assignment'][0][0],d['assignment'][0][1] = d['assignment'][0][1],d['assignment'][0][0]; v(d)
        d=copy.deepcopy(cert); d['assignment'][0][0]=True; v(d)
        d=copy.deepcopy(cert); d['right_values']=d['left_values']; v(d)
        for side in ('left','right'):
            calc=[point_table(cert['assignment'],independent_free(cert[side],g)) for g in range(1,cert['strands']+1)]
            assert calc==list(map(tuple,cert[side+'_values']))
    # syntactically altered but mathematically identical statement accepted when unbound, rejected when bound
    d=copy.deepcopy(cert); d['left'] = [1,-1]+cert['left']
    v(d,rc=0); v(d,*args)
    return args

legacy=json.loads((src/'examples/pure-commutator.json').read_text())
compact=json.loads((src/'examples/compact.json').read_text())
al=proof_cases(legacy); ac=proof_cases(compact)
v(legacy,*al,'--max-letters=1',rc=3)
v(compact,*ac,'--max-letters=1',rc=0)
print('V2 and V3 proof replay, original/syntax-sensitive binding, file/schema/field tampering: pass')

# Universal S7 collision: on two strands a pair of steps conjugates both values by their product.
# ord(AB) divides lcm(1,...,7)=420. Consequently 840 identical crossings always collide.
wt=[1]*840
assert finite.find_witness(2,wt,[]) is None
for b,expected in [(2,3),(4000,0)]:
    err=cmp(2,wt,[],b)
    check(expected,err)
    if expected==0:
        got=json.loads(err[1]); assert not got['equivalent'] and got['witness']['schema']=='artin-witness-v1'
        v(got['witness'],rc=0)
assert json.loads(check(0,cmp(3,[1,2,1],[2,1,2],100)))['equivalent']
check(3,cmp(3,[1,2,1],[2,1,2],3))
w=[1,-2]*400
check(3,cmp(3,w,[],3,False))
doc=json.loads(check(0,cmp(3,w,[],3)))
assert not doc['equivalent'] and doc['witness']['schema']==finite.SCHEMA
v(doc['witness'],'--max-letters=1',rc=0)
print('840-letter two-strand universal S7 collision -> exact non-equality / budget exit 3; braided relation -> equal / budget exit 3; 800-letter compact witness with free budget 3: pass')

# Critical ordering: an unrelated or incomplete expected statement is known-invalid before resource work.
v(legacy,'--expect-strands=3','--expect-left=','--expect-right=','--max-letters=1')
v(legacy,'--expect-left=','--max-letters=1')
print('Low-budget wrong and incomplete expected statements -> exit 2')

artifacts.cleanup()
