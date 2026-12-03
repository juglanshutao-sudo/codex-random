"""Measure immediate-exit advice against exact suffix reachability at live branch states."""
import json
from collections import deque
from functools import lru_cache
from ledger import cards
def profile(c):
    adj={};flags=0;size=0
    for name in ('lines','option'):
        for side,edges in enumerate(c[name]):
            for a,b in edges:
                bit=1<<size;size+=1
                if name=='lines':flags|=bit
                for u,v in ((a,b),(b,a)):
                    adj.setdefault((u,side),[]).append((v,bit))
    def children(node):
        u,s,mask=node
        if mask&flags==flags:return []
        return [(v,1-s,mask|bit) for v,bit in adj.get((u,s),[]) if not mask&bit]
    @lru_cache(maxsize=None)
    def can_finish(node):
        return node[2]&flags==flags or any(can_finish(n) for n in children(node))
    start=(c['start'],0,0);q=deque([(start,[start[0]])]);seen={start}
    branches=choices=lost=immediate=0;witness=None
    while q:
        node,route=q.popleft();options=children(node)
        for n in options:
            if n not in seen:seen.add(n);q.append((n,route+[n[0]]))
        if len(options)<2 or not can_finish(node):continue
        branches+=1;choices+=len(options)
        for n in options:
            if can_finish(n):continue
            lost+=1
            if not children(n):immediate+=1
            elif witness is None:
                witness=dict(prefix=route,next=n[0],following=[z[0] for z in children(n)])
    return dict(card=c['id'],solvable_fork_states=branches,candidates=choices,losing_candidates=lost,immediate_traps=immediate,delayed_traps=lost-immediate,first_delayed_example=witness)
if __name__=='__main__':
    print(json.dumps([profile(c) for c in cards()],ensure_ascii=False,indent=2))
