"""Independent rooted Prim integrator, reading only observation, mask and dimensions to solve."""
from heapq import heappop, heappush
import json
import subprocess

def wrap(a):
    return (a+128)%256-128

def edges_at(i,w,h):
    x,y=i%w,i//w
    if x>0: yield i-1
    if x+1<w: yield i+1
    if y>0: yield i-w
    if y+1<h: yield i+w

def solution(w,h,obs,mask,quality):
    score=[]
    for i,v in enumerate(obs):
        x,y=i%w,i//w
        terms=[]
        for dx,dy in [(1,0),(0,1),(1,1),(1,-1)]:
            if not (0<=x-dx<w and 0<=x+dx<w and 0<=y-dy<h and 0<=y+dy<h):continue
            lo=i-(dx+w*dy);hi=i+(dx+w*dy)
            if mask[lo] and mask[hi]:
                terms.append((wrap(v-obs[lo])-wrap(obs[hi]-v))**2)
        score.append(sum(terms)/len(terms) if terms else 32768)
    values=[None]*len(obs)
    for anchor,has_data in enumerate(mask):
        if not has_data or values[anchor] is not None:continue
        values[anchor]=obs[anchor]
        pending=[]
        def extend(i):
            for j in edges_at(i,w,h):
                if mask[j] and values[j] is None:
                    a,b=sorted((i,j))
                    cost=score[a]+score[b] if quality else int((b-a)!=1)
                    heappush(pending,(cost,a,b,i,j))
        extend(anchor)
        while pending:
            _,a,b,i,j=heappop(pending)
            if values[j] is not None:continue
            signed=wrap(obs[b]-obs[a])
            values[j]=values[i]+(signed if i==a else -signed)
            extend(j)
    return values

js="""const p=require('./phase'); const opts=JSON.parse(process.argv[1]);const r=p.run(opts);
console.log(JSON.stringify([r.data,r.scan.estimate,r.quality.estimate]));"""
for mask in ("none","hole","split"):
    for seed in (0,41,5903):
        opts=dict(seed=seed,amplitude=120,step=256,width=19,height=13,mask=mask)
        data,*expected=json.loads(subprocess.check_output(["node","-e",js,json.dumps(opts)]))
        for i,quality in enumerate((False,True)):
            got=solution(19,13,data["wrapped"],data["visible"],quality)
            assert got==expected[i]
        print(f"{mask=} {seed=} 247 observations, both rooted estimates agree")
