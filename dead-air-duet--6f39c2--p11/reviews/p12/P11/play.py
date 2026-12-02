from itertools import permutations,combinations
from collections import deque
import fitz,re,json,sys
from pathlib import Path
root=Path(sys.argv[1])
out=Path(__file__).parent
orders=set(map(''.join,permutations('ABCDE')))
w=frozenset(p for p in orders if p.index('B')<p.index('A') and p.index('D')-p.index('B')==1)
e=frozenset(p for p in orders if abs(p.index('B')-p.index('C'))==2 and abs(p.index('A')-p.index('D'))==1)
assert len(orders)==120 and len(w)==12 and len(e)==8 and w&e=={'CEBDA'}
for name,actual in [('01-west',w),('02-east',e)]:
    text=fitz.open(root/'print/last-ferry'/(name+'.pdf'))[0].get_text()
    printed={l.replace(' ','') for l in text.splitlines() if re.fullmatch('[A-E](?: *[A-E]){4}',l)}
    assert printed==actual
qs=list(map(''.join,combinations('ABCDE',2)))
def step(a,b,t,q):
    x,y=(a,b) if t==0 else (b,a)
    before=lambda p:p.index(q[0])<p.index(q[1])
    bits={before(p) for p in y}
    if len(bits)==2:return a,b,'?'
    yes=bits.pop();x=frozenset(p for p in x if before(p)==yes)
    return (*((x,y) if t==0 else (y,x)),'+' if yes else '-')
q='AE'
a,b,reply=step(w,e,0,q)
assert reply=='?'
todo=deque([(a,b,1,[(q,reply)])]);seen=set()
while todo:
    a,b,t,history=todo.popleft()
    if (a,b,t) in seen:continue
    seen.add((a,b,t))
    if len(a)==len(b)==1:
        record=dict(case='last-ferry',telegrams=history,ballots=[next(iter(a)),next(iter(b))])
        (out/'independent.json').write_text(json.dumps(record))
        print('states',len(seen),'winner',record);break
    if len(history)==8:continue
    for q in reversed(qs):
        a1,b1,reply=step(a,b,t,q);todo.append((a1,b1,1-t,history+[(q,reply)]))
else:raise AssertionError('no recovery path')
(out/'partial.json').write_text(json.dumps(dict(case='last-ferry',telegrams=[['AC','?']])))
(out/'stalled.json').write_text(json.dumps(dict(case='last-ferry',telegrams=[['AC','?']]*8,ballots=['CEBDA','CEBDA'])))
