"""独立的高精度导数积分与反求；离线运行需要 mpmath 1.3。"""
import json
from fractions import Fraction as F
from pathlib import Path
import mpmath as mp
from cord import solve

mp.mp.dps = 50
EPS = mp.mpf("1e-40")


def val(v):
    f = F(v)
    return mp.mpf(f.numerator)/f.denominator


def reference(curve, breaks):
    p = [mp.mpc(val(x),val(y)) for x,y in curve]
    def speed(t):
        h = 1-t
        return abs(3*(h*h*(p[1]-p[0])+2*h*t*(p[2]-p[1])+t*t*(p[3]-p[2])))
    def arc(t):
        if not t:
            return mp.mpf(0)
        cuts = [0]+[b for b in breaks if 0 < b < t]+[t]
        return mp.quadgl(speed,cuts)
    def point(t):
        h = 1-t
        return h**3*p[0]+3*h*h*t*p[1]+3*h*t*t*p[2]+t**3*p[3]
    return arc,point


def check(name,paths,stations,tolerance="1/1000",breaks=None,budget=4096):
    inp = dict(segments=paths,unit="mm",stations=stations,tolerance=tolerance)
    result = solve(inp,budget)
    refs = [reference(p,(breaks or {}).get(i,[])) for i,p in enumerate(paths)]
    lengths = [arc(1) for arc,_ in refs]
    total = sum(lengths)
    def inside(x,a,b):
        return val(a)-EPS <= x <= val(b)+EPS
    assert inside(total,*result["total"]), name
    records = []
    for s,r in zip(stations,result["stations"]):
        d = val(s)
        if d < 0 or d > total+EPS:
            assert r["status"] in ("out_of_range","existence_unresolved")
            records.append({"s":s,"status":r["status"]})
            continue
        assert r["status"] in (("certified",) if budget>=4096 else
                               ("coarse","existence_unresolved","certified")), (name,r)
        # Use known integral breakpoints, never the solver bracket, to localize.
        index = 0
        target = d
        while index+1<len(refs) and target > lengths[index]+EPS:
            target -= lengths[index]
            index += 1
        arc, point = refs[index]
        if abs(target) <= EPS:
            t = mp.mpf(0)
        elif abs(target-lengths[index]) <= EPS:
            t = mp.mpf(1)
        else:
            a,b = mp.mpf(0),mp.mpf(1)
            for _ in range(110):
                t = (a+b)/2
                error = arc(t)-target
                if abs(error)<EPS:
                    break
                if error<0:
                    a=t
                else:
                    b=t
        pos = point(t)
        interval = next(q["t"] for q in r["parameters"] if q["segment"]==index+1)
        # Reference bisection also has finite width.
        assert val(interval[0])-mp.mpf("1e-30")<=t<=val(interval[1])+mp.mpf("1e-30"), name
        x0,y0,x1,y1=r["bbox"]
        assert inside(pos.real,x0,x1) and inside(pos.imag,y0,y1), (name,t,pos,r)
        w = r["witness"]
        j = w["segment"]-1
        actual = sum(lengths[:j])+refs[j][0](val(w["t"]))
        assert inside(actual,*w["prefix"])
        assert abs(actual-d)<=val(w['residual_upper'])+EPS
        if r["status"]=="certified":
            assert max(r["diameter_upper"],w["residual_upper"])<=F(tolerance)
        records.append({"s":s,"status":r["status"],"reference_segment":index+1,
                        "reference_t":mp.nstr(t,22),"reference_point":[mp.nstr(pos.real,22),mp.nstr(pos.imag,22)],
                        "actual_residual":mp.nstr(abs(actual-d),12),"residual_upper":str(w["residual_upper"])})
    return {"case":name,"length":mp.nstr(total,26),"interval":list(map(str,result["total"])),
            "leaves":result["leaves"],"stations":records}


def main():
    cubic = [[0,0],[0,0],[0,0],[8,0]]
    zero = [[8,0]]*4
    retrace = [[0,0],[1,0],[1,0],[0,0]]
    # (3u²,u³), u=2t-1, has a stationary semicubical cusp at t=1/2.
    cusp = [[3,-1],[-1,1],[-1,-1],[3,1]]
    shallow = [[10**12,10**12],[10**12+1,10**12+1],[10**12+99,10**12+1],[10**12+100,10**12]]
    records = [
        check("nonuniform", [cubic], [-1,0,1,4,8,9]),
        check("backtrack",[retrace],[0,"3/4",1,"3/2"],breaks={0:[mp.mpf(".5")]}),
        check("cusp",[cusp],[1,3,4],breaks={0:[mp.mpf(".5")]}),
        check("compound plateau",[cubic,zero,[[8,0],[8,1],[8,2],[8,3]]],[7,8,9,11,12]),
        check("fully flat",[zero,zero],[0,1]),
        check("large shallow",[shallow],[50]),
        check("budget 1",[cusp],[1,7,12],breaks={0:[mp.mpf(".5")]},budget=1),
    ]
    j = solve(dict(unit="mm",tolerance="1/100",stations=[8],segments=[cubic,zero,[[8,0],[9,0],[10,0],[11,0]]]))
    assert j['stations'][0]['parameters']==[dict(segment=1,t=[1,1]),dict(segment=2,t=[0,1]),dict(segment=3,t=[0,0])]
    r = solve(dict(unit="u",tolerance="1/1000",stations=["1/2"],segments=[retrace]))
    reverse = solve(dict(unit="u",tolerance="1/1000",stations=[1],segments=[retrace[::-1]]))
    both = [entry["stations"][0]["parameters"][0]["t"] for entry in [r,reverse]]
    assert max(both[0][0],1-both[1][1]) <= min(both[0][1],1-both[1][0])
    scaled = solve(dict(unit="u",tolerance="7/1000",stations=["7/2"],segments=[[[7*x,7*y] for x,y in retrace]]))
    assert scaled['stations'][0]['parameters']==r['stations'][0]['parameters']
    print(json.dumps(records,ensure_ascii=False,indent=2))

if __name__ == "__main__":
    main()
