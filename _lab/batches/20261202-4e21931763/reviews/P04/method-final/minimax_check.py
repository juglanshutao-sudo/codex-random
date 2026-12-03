"""Compute mixed-distribution regret directly against the best physical layout at each mix."""
from itertools import permutations
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def all_counts(total, size):
    if size==1:
        yield (total,)
        return
    for i in range(total+1):
        for tail in all_counts(total-i,size-1):
            yield (i,)+tail


def direct(case, published, denom):
    instructions=list(case['instructions'])
    slots=case['slots']
    cost={}
    for tail in permutations(range(1,slots),len(instructions)-1):
        v=(0,)+tail
        pos=dict(zip(instructions,v))
        waits=[]
        for route in case['paths'].values():
            t=work=0
            for src,dst in zip(route,route[1:]):
                dur=1+case['instructions'][src]
                turns=-((pos[dst]-t-dur)//slots)
                t=pos[dst]+turns*slots
                work+=dur
            waits.append(t-work)
        cost[v]=tuple(waits)
    # The endpoints are in the grid. Every other grid row is an independent potential counterexample
    # to reducing worst regret to the vertices; optimum is recomputed against the full layout set.
    unique=set(cost.values())
    worst={v:0 for v in unique}
    for profile in all_counts(denom,len(case['paths'])):
        score={v:sum(n*c for n,c in zip(profile,v)) for v in unique}
        optimum=min(score.values())
        worst={v:max(old,score[v]-optimum) for v,old in worst.items()}
    minimax=min(worst.values())
    winners=[layout for layout,vec in cost.items() if worst[vec]==minimax]
    secondary=min(sum(cost[l]) for l in winners)
    finalists=[l for l in winners if sum(cost[l])==secondary]
    reported=published['minimax']
    assert minimax==reported['worst_regret']*denom
    assert [len(winners),len(finalists)]==[reported['primary_ties'],reported['secondary_ties']]
    selected=tuple(reported['layout'][s] for s in instructions)
    assert min(finalists)==selected
    print(case['name'], 'layout count',len(cost),'mixtures',sum(1 for _ in all_counts(denom,len(case['paths']))),
          'max regret per loop',minimax/denom,'ties',len(winners),len(finalists),'selected waits',cost[selected])


root=Path(sys.argv[1]).resolve()
summary=json.loads((root/'evidence/summary.json').read_text())
for slug,r in summary.items():
    direct(json.loads((root/'examples'/f'{slug}.json').read_text()), r, 37)
# Four paths, one self-loop, unequal delays incl. more than one full turn, and a zero-frequency path.
custom={'name':'four-path audit','slots':6,'instructions':{'A':2,'B':8,'C':0,'D':3,'E':1},
        'paths':{'p':['A','B','C','D','E','A'],'q':['A','E','D','C','B','A'],'r':['A','D','E','C','A'],'s':['A','A']},
        'profiles':{'train':{'p':2,'q':1,'r':5,'s':0}}}
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/'audit.json'
    path.write_text(json.dumps(custom))
    cli=subprocess.run([sys.executable,str(root/'drum.py'),str(path),'--mix','1,4,2,0','--strategy','robust'],
                       stdout=subprocess.PIPE,check=True)
    direct(custom,json.loads(cli.stdout),9)
