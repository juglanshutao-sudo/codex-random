from fractions import Fraction
from pathlib import Path
from itertools import permutations, combinations
from collections import defaultdict,deque
import hashlib,sys,json,re
import fitz

root=Path(sys.argv[1])
out=Path(__file__).parent
orders=list(map(''.join,permutations('ABCDE')))
questions=list(map(''.join,combinations('ABCDE',2)))
pred={q: frozenset(w for w in orders if w.index(q[0])<w.index(q[1])) for q in questions}
reports=json.loads((root/'evidence/policies.json').read_text())
result={}
for case in ('last-ferry','paper-storm'):
    if case=='last-ferry':
        a=frozenset(p for p in orders if p.index('B')<p.index('A') and 'BD' in p)
        b=frozenset(p for p in orders if abs(p.index('A')-p.index('D'))==1 and abs(p.index('B')-p.index('C'))==2)
        menus=[['CE','DE'],['AB','AD','BE']]
    else:
        a=frozenset(p for p in orders if p.index('A')<p.index('C') and 'BE' in p)
        b=frozenset(p for p in orders if p.index('B')<p.index('A') and abs(p.index('A')-p.index('D'))==3)
        menus=[['AB','DE'],['AC','AE','BE']]
    for label,expect in [('01-west',a),('02-east',b)]:
        t=fitz.open(root/'print'/case/(label+'.pdf'))[0].get_text()
        printed=set(l.replace(' ','') for l in t.splitlines() if re.fullmatch(r'[A-E](?: *[A-E]){4}',l))
        assert printed==expect
    def update(x,y,q):
        yes=y&pred[q]
        if yes==y:return x&pred[q],'+'
        if not yes:return x-pred[q],'-'
        return x,'?'
    probs={}
    for mode in ('unrestricted','open_only','most_balanced','paper_dial'):
        dist={(a,b):Fraction(1)}
        for t in range(8):
            nxt=defaultdict(Fraction)
            for pair,prob in dist.items():
                x,y=pair if t%2==0 else pair[::-1]
                if len(x)==len(y)==1:
                    nxt[pair]+=prob;continue
                qs=menus[t%2] if mode=='paper_dial' else questions
                counts=[min(len(x&pred[q]),len(x-pred[q])) for q in qs]
                if mode=='most_balanced':qs=[q for q,score in zip(qs,counts) if score==max(counts)]
                if mode in ('open_only','paper_dial'):qs=[q for q,score in zip(qs,counts) if score] or qs
                for q in qs:
                    new,_=update(x,y,q)
                    nxt[(new,y) if t%2==0 else (y,new)]+=prob/len(qs)
            dist=nxt
        assert sum(dist.values())==1
        won=sum(p for (x,y),p in dist.items() if len(x)==len(y)==1)
        assert str(won)==reports[case][mode]['fraction']
        probs[mode]=str(won)
    todo=deque([(a,b,0,[])]);seen=set()
    while todo:
        x,y,t,h=todo.popleft()
        if (x,y,t) in seen:continue
        seen.add((x,y,t))
        if len(x)==len(y)==1:
            r={'case':case,'telegrams':h,'ballots':[next(iter(x)),next(iter(y))]}
            (out/(case+'-final-play.json')).write_text(json.dumps(r));break
        for q in reversed(questions):
            if not h and q!='AE':continue
            nt,reply=update(x,y,q)
            todo.append((y,nt,1-t,h+[[q,reply]]))
    result[case]=dict(sizes=[len(a),len(b)],intersection=list(a&b),probabilities=probs,play=r)
print(json.dumps(result,indent=2))
