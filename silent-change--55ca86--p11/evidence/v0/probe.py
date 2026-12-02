"""Finite, beat-indexed exhaustive model. Run with Python 3."""
from itertools import product
from collections import defaultdict
from dataclasses import dataclass

TRACK = {'L':'PC','C':'LTR','R':'C','P':'LT','T':'PC'}
@dataclass
class Plot:
    start: tuple
    end: tuple
    quiet: tuple = ()
    actor: tuple = ()
    limit: int = 6

def possibilities(pos, face, group, beat, q):
    yield pos, face, 'hold'
    if group == 1 or beat not in q:
        for dst in TRACK[pos]:
            yield dst, face, dst
    if pos == 'T' and beat not in q:
        yield pos, 1-face, 'flip'

def search(p, single=False):
    frontier = {p.start:(1,[])}
    rows = []
    for beat in range(1, p.limit+1):
        dest = {}
        for state,(ways,history) in frontier.items():
            a,af,b,bf = state
            for (aa,u,x),(bb,v,y) in product(possibilities(a,af,0,beat,p.quiet),possibilities(b,bf,1,beat,p.quiet)):
                if aa==bb or (a==bb and b==aa):continue
                if single and x!='hold' and y!='hold':continue
                if any(n==beat and site in (a,b,aa,bb) for n,site in p.actor):continue
                new = (aa,u,bb,v)
                if new not in dest:dest[new]=(0,history+[(x,y)])
                dest[new] = (dest[new][0]+ways,dest[new][1])
        frontier=dest
        rows.append((beat,len(dest),dest.get(p.end,(0,[]))[0]))
        if p.end in dest:return rows, dest[p.end][1]
    return rows,[]
if __name__=='__main__':
    cases = {
        'first':Plot(('P',0,'R',0),('C',1,'R',0),limit=3),
        'cross':Plot(('L',0,'R',0),('R',0,'L',0),limit=5),
        'last / early silence':Plot(('L',0,'R',0),('C',1,'R',1),(1,),((3,'L'),)),
        'last / late silence':Plot(('L',0,'R',0),('C',1,'R',1),(6,),((3,'L'),)),
        'last / early light':Plot(('L',0,'R',0),('C',1,'R',1),(1,),((3,'L'),),5)
    }
    for name,p in cases.items():
        print(name,'joint',search(p),'individual only',search(p,True))
