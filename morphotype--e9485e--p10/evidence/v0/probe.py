"""Small independent scalar pilot, before UI work. Reflect a blocked neighbour."""
import json

def simulate(walled, feed, kill):
    w,h=48,32
    v=[0.65 if (i%w-18)**2+(i//w-16)**2<=16 else 0 for i in range(w*h)]
    u=[1-x for x in v]
    for _ in range(700):
        a,b=u.copy(),v.copy()
        for i in range(w*h):
            x,y=i%w,i//w
            if walled and x==24: continue
            near=[yy*w+xx for xx,yy in ((x-1,y),(x+1,y),(x,y-1),(x,y+1))
                  if 0<=xx<w and 0<=yy<h and not(walled and xx==24)]
            rx=u[i]*v[i]**2
            a[i]=u[i]+.16*sum(u[j]-u[i] for j in near)-rx+feed*(1-u[i])
            b[i]=v[i]+.08*sum(v[j]-v[i] for j in near)+rx-(feed+kill)*v[i]
        u,v=a,b
    return {'right_max':max(v[i] for i in range(w*h) if i%w>24),
            'active_cells':sum(n>.15 for n in v),'v_range':[min(v),max(v)]}
def pair(feed,kill):
    return {'feed':feed,'kill':kill,'unblocked':simulate(False,feed,kill),'wall':simulate(True,feed,kill)}

initial=pair(.0367,.0649)
revised=pair(.036,.060)
print(json.dumps({'first':initial,'second':revised},indent=2))
assert revised['unblocked']['right_max']>.05 and revised['wall']['right_max']==0 and revised['wall']['active_cells']>10
