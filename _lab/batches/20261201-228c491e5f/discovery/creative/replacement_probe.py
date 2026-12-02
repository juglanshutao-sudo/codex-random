"""Two bounded replacement mechanism checks and one alternate, prior to production."""
import itertools
import json
import math

def closest(a, b, c, d):
    r=[x-y for x,y in zip(a,c)]
    v=[(y-x)-(w-z) for x,y,z,w in zip(a,b,c,d)]
    speed2=sum(u*u for u in v)
    phase=max(0,min(1,-sum(x*y for x,y in zip(r,v))/speed2)) if speed2 else 0
    return [phase,math.hypot(*(x+phase*y for x,y in zip(r,v)))]

def stage():
    checks={
        'simultaneous_crossing':closest((0,0),(4,4),(4,0),(0,4)),
        'same_path_fixed_spacing':closest((0,0),(4,4),(1,0),(5,4)),
        'one_stationary':closest((0,0),(8,0),(4,2),(4,2)),
    }
    assert checks['simultaneous_crossing']==[.5,0]
    assert checks['same_path_fixed_spacing']==[0,1]
    assert checks['one_stationary']==[.5,2]
    return checks

def glide(turn,time_step):
    x,y,vx,vy=0.,0.,0.,4.
    mu=.8
    while (speed:=math.hypot(vx,vy))>1e-9:
        dt=min(time_step,speed/mu)
        speed_next=max(0,speed-mu*dt)
        angle=math.atan2(vx,vy)+turn*.09*dt
        nvx,nvy=math.sin(angle)*speed_next,math.cos(angle)*speed_next
        x+=(vx+nvx)*dt*.5
        y+=(vy+nvy)*dt*.5
        vx,vy=nvx,nvy
    return [round(x,5),round(y,5)]

def ice():
    shots={str(i):glide(i,1/120) for i in [-1,0,1]}
    assert shots['0']==[0,10]
    assert shots['1'][0]==-shots['-1'][0]
    # 1D equal mass impact; stress check linear momentum and nonincreasing energy.
    pairs=[(a,b) for a in (1,2,3) for b in (-2,-1,0,.5)]
    for a,b in pairs:
        e=.83
        u,v=(a+b-e*(a-b))/2,(a+b+e*(a-b))/2
        assert abs((u+v)-(a+b))<1e-12 and u*u+v*v<=a*a+b*b+1e-12
    return {'positions_120Hz':shots,'60Hz_right':glide(1,1/60),'1d_collision_cases':len(pairs)}

def cards():
    # Two observers may respond to one cue in either order; a gate must see both.
    prereq={'start':set(),'cup':{'start'},'paper':{'start'},'chair':{'cup','paper'},'fold':{'chair'},'end':{'fold'}}
    orders=[p for p in itertools.permutations(prereq) if all(prereq[v]<=set(p[:k]) for k,v in enumerate(p))]
    return {'legal_orders':orders, 'all_end_same':all(p[-1]=='end' for p in orders)}
print(json.dumps({'P10':stage(),'P11':ice(),'ALT':cards()},indent=2))
