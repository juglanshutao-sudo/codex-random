"""Independent tuple-board generator and full minimax for small reachable endings."""
from functools import lru_cache
import json
from pathlib import Path
from random import Random

ROOT = Path(__file__).resolve().parents[1]

def fresh(n):
    return tuple((r+c)%2+1 for r in range(n) for c in range(n))

def legal(b,s):
    n=int(len(b)**.5)
    holes=[i for i,v in enumerate(b) if not v]
    if not holes:
        centers=(n//2-1,n//2)
        return [(i,i) for i,v in enumerate(b) if v==s and ((i//n in (0,n-1) and i%n in (0,n-1)) or (i//n in centers and i%n in centers))]
    if len(holes)==1:
        r,c=divmod(holes[0],n)
        return [(i,i) for i,v in enumerate(b) if v==s and abs(i//n-r)+abs(i%n-c)==1]
    result=[]
    for dest in holes:
        y,x=divmod(dest,n)
        for dy,dx in ((1,0),(0,-1),(-1,0),(0,1)):
            r,c=y,x
            while 0<=r+2*dy<n and 0<=c+2*dx<n and b[(r+dy)*n+c+dx]==3-s:
                r+=2*dy
                c+=2*dx
                if b[r*n+c]:
                    if b[r*n+c]==s: result.append((r*n+c,dest))
                    break
    return sorted(result)

def after(b,s,m):
    v=list(b)
    a,z=m
    v[a]=0
    if a!=z:
        n=int(len(b)**.5)
        step=(1 if z>a else -1)*(1 if a//n==z//n else n)
        for i in range(a+step,z,step*2): v[i]=0
        v[z]=s
    return tuple(v)

@lru_cache(None)
def value(b,s):
    results=[value(after(b,s,m),3-s) for m in legal(b,s)]
    wins=[d for w,d in results if not w]
    return (True,min(wins)+1) if wins else (False,max((d for w,d in results),default=-1)+1)

def search():
    random=Random(71310)
    for trial in range(2400):
        b,s,h=fresh(6),1,[]
        while choices:=legal(b,s):
            if len(h)>18 and s==1 and sum(bool(v) for v in b)<=13:
                for a,z in choices:
                    farther=(a,2*z-a)
                    if farther in choices and (a%6==z%6 or a//6==farther[1]//6) and not value(after(b,s,(a,z)),2)[0] and value(after(b,s,farther),2)[0]:
                        report={'size':6,'moves':h,'board':b,'short':[a,z],'long':farther,'outcomes':[value(after(b,s,(a,z)),2),value(after(b,s,farther),2)]}
                        print('seed 71310; reached game',trial+1,'after',len(h),'plies; black to move')
                        print(json.dumps(report))
                        return report
            m=random.choice(choices)
            h.append(m)
            b,s=after(b,s,m),3-s
    raise RuntimeError('No reachable witness in budget')

if __name__=='__main__':
    print('V0 independent tuple board + exhaustive win/loss:')
    report=search()
    (ROOT/'demo/study-source.json').write_text(json.dumps(report,indent=2)+'\n')
