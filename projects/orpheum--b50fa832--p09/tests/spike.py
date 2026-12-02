"""Six-beat paper score, before production. No improvisation or act breaks."""
from collections import defaultdict
from itertools import product

# actor, chair, lamp, line spend. None means irrelevant this cue.
SCORE = [(0,None,None,0), (None,None,0,1), (1,None,None,0),
         (None,1,None,0), (None,None,1,1), (2,2,2,1)]
INITIAL = (0,0,0,1)

def moves(state):
    a,c,l,b = state
    for x,y in product(('hold','left','right','study'), ('hold','left','right','lamp0','lamp1','lamp2')):
        na = a + (x=='right') - (x=='left')
        nc = c + (y=='right') - (y=='left')
        if not (0<=na<=2 and 0<=nc<=2) or (x=='study' and b==2): continue
        if na!=a and nc!=c and {a,na}=={c,nc}: continue
        nl = int(y[-1]) if y.startswith('lamp') else l
        if y.startswith('lamp') and nl==l: continue
        yield (x,y), (na,nc,nl,b+(x=='study'))

def misses(state, cue):
    return sum(n is not None and n!=v for v,n in zip(state[:3],cue[:3])) + (state[3]<cue[3])

def after(s,q):
    return (*s[:3],max(0,s[3]-q[3]))

def main():
    layer={INITIAL:{()}}; greedy=INITIAL
    for i,q in enumerate(SCORE):
        dest=defaultdict(set)
        for s,firsts in layer.items():
            for m,t in moves(s):
                if misses(t,q)==0: dest[after(t,q)].update({m} if i==0 else firsts)
        layer=dest
        m,t=min(moves(greedy),key=lambda pair:(misses(pair[1],q),sum(v!='hold' for v in pair[0])))
        print(i+1,'reachable perfect states',len(layer),'greedy',m,'misses',misses(t,q))
        greedy=after(t,q)
    firsts=set().union(*layer.values())
    print('perfect lines from distinct opening pairs',sorted(firsts))
    assert len(firsts)>=2 and misses(t,q)>0

if __name__=='__main__': main()
