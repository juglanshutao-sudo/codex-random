"""Exhaustive alternating-trail search and independent chronological validator."""
from pathlib import Path
import json, argparse
from functools import lru_cache
ROOT = Path(__file__).resolve().parents[1]

def cards():
    return json.loads((ROOT/'src/cards.js').read_text().split(' = ',1)[1].strip().rstrip(';'))

def explore(c):
    adj={};must=0;num=0
    for typ in ('lines','option'):
        for s,group in enumerate(c[typ]):
            for a,b in group:
                bit=1<<num;num+=1
                if typ=='lines':must|=bit
                for u,v in ((a,b),(b,a)):adj.setdefault((s,u),[]).append((v,bit))
    @lru_cache(maxsize=None)
    def visit(u,side,mask):
        if mask & must == must:return 1,0,0
        results=[visit(v,1-side,mask|bit) for v,bit in adj.get((side,u),[]) if not mask&bit]
        return (sum(z[0] for z in results),sum(z[1] for z in results) if results else 1,
                1 + min((z[2] for z in results if z[0]),default=999))
    def path(dead):
        u=c['start'];side=mask=0;route=[u]
        while mask&must!=must:
            options=[(v,bit) for v,bit in adj.get((side,u),[]) if not mask&bit and visit(v,1-side,mask|bit)[dead]]
            e=(options[0] if dead else min(options,key=lambda z:visit(z[0],1-side,mask|z[1])[2])) if options else None
            if not e:break
            u,bit=e;mask|=bit;side=1-side;route.append(u)
        return route
    n,d,_=visit(c['start'],0,0)
    return dict(solutions=n,dead_ends=d,states=visit.cache_info().currsize,example=path(0) if n else None,dead_example=path(1) if d else None)

def replay(c,events,final=True):
    allowed={(s,*sorted(e)) for s in (0,1) for group in ('lines','option') for e in c[group][s]}
    remaining={(s,*sorted(e)) for s in (0,1) for e in c['lines'][s]}
    u,used=c['start'],set()
    for i,(s,v) in enumerate(events):
        if not remaining:raise ValueError('收针后继续')
        if s!=i%2:raise ValueError('针面错误')
        edge=(s,*sorted([u,v]))
        if edge in used:raise ValueError('重复线段')
        if edge not in allowed:raise ValueError('孔间无线')
        used.add(edge);remaining.discard(edge);u=v
    if remaining and final:raise ValueError('仍有必走线')
    return sorted(remaining)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--card');p.add_argument('--path',help='comma-separated holes including start')
    p.add_argument('--v0',action='store_true',help='use first nest draft')
    args=p.parse_args()
    if args.card and args.card not in [c['id'] for c in cards()]:p.error('未知图卡')
    for c in cards():
        if args.v0 and c['id']=='return':c['lines'][1]=json.loads((ROOT/'evidence/baseline/finale-back.json').read_text())
        if args.card and args.card!=c['id']:continue
        if args.path:
            r=[int(n) for n in args.path.split(',')]
            if r[0]!=c['start']:p.error('起孔错误')
            try:replay(c,[(i%2,v) for i,v in enumerate(r[1:])])
            except ValueError as e:p.error(str(e))
            print(c['id'],'验解通过')
        else:print(c['id'],json.dumps(explore(c)))
