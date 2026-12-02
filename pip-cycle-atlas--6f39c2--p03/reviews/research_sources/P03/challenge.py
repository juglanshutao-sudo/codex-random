"""Literal independent checks of published six-die counts and an unregistered complement domain."""
from pathlib import Path
from itertools import combinations_with_replacement, combinations, permutations
from collections import Counter
import json
import subprocess
import sys
base=Path(sys.argv[1])
def margin(x,y):
    return sum((a>b)-(a<b) for a in x for b in y)
def graph(dice):
    return {(a,b):margin(a,b) for a in dice for b in dice}
def histogram(dice,edges):
    result=Counter()
    for a,b,c in combinations(dice,3):
        trio=edges[a,b],edges[b,c],edges[c,a]
        if all(x>0 for x in trio) or all(x<0 for x in trio):
            result[min(map(abs,trio))]+=1
    return dict(sorted(result.items()))
dice=[a for a in combinations_with_replacement(range(1,7),6) if sum(a)==21]
edge=graph(dice)
counter=Counter((edge[a,c]>0)-(edge[a,c]<0) for a,b,c in permutations(dice,3) if edge[a,b]>0 and edge[b,c]>0)
print('Conrey et al. six-sided proper dice:',len(dice),'two-step paths=',sum(counter.values()), 'A>C/tie/C>A=',counter[1],counter[0],counter[-1])
assert (len(dice),sum(counter.values()),counter[1],counter[0],counter[-1])==(32,4417,1756,930,1731)
U=set(range(1,14))
dice=[a for a in combinations(sorted(U),4) if sum(a)==25]
duals={a:tuple(sorted(U-set(a))) for a in dice}
edge=graph(dice); de=graph(list(duals.values()))
assert all(edge[a,b]==de[duals[a],duals[b]] for a,b in combinations(dice,2))
out=subprocess.check_output([sys.executable,'-B',base/'atlas.py','solve','4','13','25','--distinct'])
result=json.loads(out)
h=histogram(dice,edge)
assert result['cycle_histogram']=={str(k):v for k,v in h.items()}
print('M=13,d=4,S=25',len(dice),'dice; independently checked',len(list(combinations(dice,2))),'edges; histogram=',h)
cmd=[sys.executable,'-B',str(base/'atlas.py'),'solve']
empty=json.loads(subprocess.check_output(cmd+['3','5','16','--distinct']))
c=empty['complement']
print('Infeasible original:',empty['feasible_dice'],'complement=',c['status'],c['sides'],c['sum'])
p=subprocess.run(cmd+[str(c['sides']),'5',str(c['sum']),'--distinct'],capture_output=True,text=True)
print('Replaying the returned dual domain:',p.returncode,p.stderr.strip())
