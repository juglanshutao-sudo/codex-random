"""Generate two-procedure programs and independently follow all finite reference states."""
from collections import Counter
from itertools import product
from pathlib import Path
import sys
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
from closure import analyze
from replay import verify

# R returns; 0 and 1 assign that integer; n passes the parameter; D takes its predecessor.
def endpoint(op,target):
    if op=='R':return {'return':'n'}
    val={'0':0,'1':1,'n':'n','D':{'pred':'n'}}[op]
    return {'call':target,'args':[val]}

def procedure(z,p,target):
    return {'params':['n'],'body':{'if0':'n','zero':endpoint(z,target),'positive':endpoint(p,target)}}

def loops(scheme,entry,value):
    seen=set()
    while (entry,value) not in seen:
        seen.add((entry,value))
        op=scheme[entry][value!=0]
        if op=='R':return False
        if op=='D':value -= 1
        elif op in ('0','1'):value=int(op)
        entry=1-entry
    return True

transitions=list(product('R01n','R01nD'))
counts=Counter()
for a,b in product(transitions,repeat=2):
    scheme=(a,b)
    program={'functions':{'f':procedure(*a,'g'),'g':procedure(*b,'f')}}
    result=analyze(program,1024)
    verify(program,result)
    cycle=any(loops(scheme,f,n) for f in (0,1) for n in (0,1,2))
    counts[('concrete cycle' if cycle else 'all six return',result['status'])]+=1
    assert not (cycle and result['status']=='proved'), (a,b,result)
print('400 programs, six starts/program, each state trajectory stops or repeats inside the closed set {f,g}×{0,1,2}.')
for k,v in sorted(counts.items()):print(*k,v)
