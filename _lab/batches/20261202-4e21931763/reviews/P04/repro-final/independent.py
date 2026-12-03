"""Independent round-by-round regret for deterministic and randomized pre-placement on two loops."""
import itertools,json,subprocess,sys
from fractions import Fraction
from pathlib import Path

case=json.loads(Path('examples/balanced.json').read_text())
def waits(layout,trace):
    head=0
    idle=0
    for a,b in zip(trace,trace[1:]):
        assert head==layout[a]
        head=(head+1+case['instructions'][a])%case['slots']
        while head!=layout[b]:
            head=(head+1)%case['slots']
            idle+=1
    return idle
costs=[]
for selected in itertools.permutations(range(1,4),2):
    layout=dict(zip('ABC',(0,)+selected))
    costs.append(tuple(waits(layout,t) for t in case['paths'].values()))
unique=sorted(set(costs))
assert unique==[(1,5),(5,1)]
total=30
minimax=min(max(max((a*x+b*(total-x))-min(u*x+v*(total-x) for u,v in unique),0)
                    for x in range(total+1)) for a,b in costs)
assert Fraction(minimax,total)==4
# Draw one layout with equal probability before observing the workload.
mixed=tuple(Fraction(a+b,2) for a,b in zip(*unique))
loss=[((mixed[0]*x+mixed[1]*(total-x))-min(u*x+v*(total-x) for u,v in unique))/total for x in range(total+1)]
record=json.loads(subprocess.check_output([sys.executable,'drum.py','examples/balanced.json']))['minimax']
assert record['worst_regret']==4 and max(loss)==2
print('explicit physical waits',costs,'frozen CLI fixed-layout minimax regret',record['worst_regret'])
print('fairly randomized one-time choice expected waits',*[str(v) for v in mixed])
print('worst expected regret among 31 workloads, including pure endpoints',max(loss))
print('each pure endpoint has expected regret 2, proving the value on the full segment by convexity')
