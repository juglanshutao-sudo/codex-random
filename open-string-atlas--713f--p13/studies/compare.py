"""Compare the complete phrase against per-event greed and a separate DFS oracle."""
from functools import lru_cache
from itertools import product
from pathlib import Path
from random import Random
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from engine import arrange, load_score, shapes, solve

# Independent definition: choose a physical course and an individual finger
# simultaneously, checking the resulting hand after all voices are placed.
def placements(pitches, opens, top, span):
    rows=[]
    for anchor in range(1,top+1):
        options=[]
        for note in pitches:
            valid=[]
            for s,op in enumerate(opens):
                off=note-op
                if not 0<=off<=top:
                    continue
                if off==0:
                    valid.append((s,off,0))
                    continue
                for f,(low,high) in enumerate(((-1,0),(1,2),(3,4),(5,6)),1):
                    if anchor+low<=off<=anchor+high:
                        valid.append((s,off,f))
            options.append(valid)
        for chord in product(*options):
            used=[s for s,k,f in chord]
            if used and (len(set(used))<len(used) or len(used)!=max(used)-min(used)+1):
                continue
            pressed=[k for s,k,f in chord if k]
            width=max(pressed)-min(pressed) if pressed else 0
            if width>span:
                continue
            groups=[[(s,k) for s,k,idx in chord if idx==f] for f in range(1,5)]
            if any(g and (len(set(k for _,k in g))>1 or max(s for s,_ in g)-min(s for s,_ in g)+1!=len(g)) for g in groups):
                continue
            rows.append((anchor,2*len(pressed)+width+(abs(anchor-2) if pressed else 0)))
    return set(rows)


def exact(events, opens, limit, span):
    options=[placements(notes,opens,limit,span) for notes,b in events]
    if any(not x for x in options):
        return None
    @lru_cache(None)
    def walk(i,anchor):
        if i==len(events):
            return 0
        return min(local+3*abs(a-anchor)+walk(i+1,a) for a,local in options[i])
    return walk(0,2)


def greedy(events, opens, limit, span):
    a=2
    total=0
    for notes,b in events:
        states,_=shapes(notes,opens,limit,span)
        n=min(states,key=lambda s:(s.effort+3*abs(s.anchor-a),s.anchor))
        total+=n.effort+3*abs(n.anchor-a)
        a=n.anchor
    return total


if __name__=='__main__':
    r=Random(713)
    raw=json.loads((Path(__file__).resolve().parents[1]/'examples/crosswind.json').read_text())
    _,_,std,tunings,events,top,span=load_score(raw)
    for name,op in tunings:
        answer=solve(events,op,std,top,span)
        v=exact(events,op,top,span)
        assert answer['cost']==v
        print(f'{name}: greedy {greedy(events,op,top,span)} / phrase {v}')
    counts=[0,0]
    witness=None
    for _ in range(320):
        op=r.choice(tunings)[1]
        limit=r.randrange(3,11)
        reach=r.randrange(2,7)
        ev=[(tuple(r.choice(op)+r.randrange(limit+1) for _ in range(r.randrange(0,4))),1) for __ in range(r.randrange(1,7))]
        target=exact(ev,op,limit,reach)
        result=solve(ev,op,std,limit,reach)
        assert result.get('cost')==target
        counts[int(target is not None)]+=1
        if target is not None:
            g=greedy(ev,op,limit,reach)
            if g>target and witness is None:
                witness=(ev,op,limit,reach,g,target)
    print('DFS agreement:',counts[1],'feasible +',counts[0],'infeasible; seed 713')
    assert witness is not None
    print('Greedy counterexample (events, opens, max stop/span, greedy, exact):',witness)
