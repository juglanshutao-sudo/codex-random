"""理想简单行星排的装配几何，角度均按固定坐标系逆时针。"""
import itertools
import math
import re
from fractions import Fraction as F


def angle(value, grid):
    if type(value) not in (str, int) or not re.fullmatch(r"[+-]?[0-9]{1,18}(?:/[1-9][0-9]{0,8})?", str(value)):
        raise ValueError("孔位请用整圈整数或分数，例如 -1/7，分母最多九位")
    a = F(value) % 1
    if a.denominator // math.gcd(a.denominator, grid) > 1_000_000:
        raise ValueError("相位格点以外的分母因子超过一百万")
    return a


def parse(doc):
    fields = {"sun", "planet", "ring", "module_mm", "holes"}
    if not isinstance(doc, dict) or set(doc) != fields:
        raise ValueError("需要 sun、planet、ring、module_mm、holes 五个字段")
    s, p, r = (doc[key] for key in ("sun", "planet", "ring"))
    if any(type(n) is not int or not 3 <= n <= 360 for n in (s,p,r)):
        raise ValueError("每个齿数应为 3 到 360 的整数")
    m = doc["module_mm"]
    if type(m) not in (int, float) or not 0.01 <= m <= 20:
        raise ValueError("模数应为 0.01 至 20 mm 的有限数")
    raw = doc["holes"]
    if not isinstance(raw, list) or not 1 <= len(raw) <= 12:
        raise ValueError("holes 需要 1 至 12 个逆时针孔位，以整圈为单位")
    return s,p,r,m,[angle(a,s+r) for a in raw]


def clearance(s,p,m,a,b):
    arc = abs(b-a) % 1
    arc = min(arc, 1-arc)
    known = {F(0):0, F(1,6):0.5, F(1,2):1}
    chord = (s+p)*(known[arc] if arc in known else math.sin(math.pi*float(arc)))
    gap = chord - (p+2)
    if arc not in known and abs(gap) < 1e-12*(s+p):
        state = "临界待复核"
    else:
        state = "相切" if gap == 0 else "重叠" if gap < 0 else "分离"
    return chord*m, gap*m, state


def evaluate(s,p,r,m,angles):
    base = angles[0]
    ring_orientation = base + F(p,2*r)
    holes = []
    for i,a in enumerate(angles,1):
        sun_face = s*(a-base) % 1
        orientation = (a+F(1,2)+(s*(a-base)-F(1,2))/p) % F(1,p)
        inner = p*(a+F(1,2)-orientation) % 1
        outer = p*(a-orientation) % 1
        ring_face = r*(a-ring_orientation) % 1
        holes.append(dict(id=i,turn=str(a),planet_orientation=str(orientation),
                          sun_face=str(sun_face),planet_inner_face=str(inner),
                          planet_outer_face=str(outer),ring_face=str(ring_face),
                          sun_residue=str((sun_face+inner-F(1,2)) % 1),
                          ring_residue=str((ring_face-outer-F(1,2)) % 1)))
    pairs = []
    for (i,a),(j,b) in itertools.combinations(enumerate(angles,1),2):
        d,gap,state = clearance(s,p,m,a,b)
        pairs.append(dict(i=i,j=j,axis_mm=d,tip_gap_mm=gap,state=state))
    coaxial = s+2*p == r
    phase = all(h["ring_residue"]=="0" for h in holes)
    clear = all(q["state"]=="分离" for q in pairs)
    return dict(pass_all=coaxial and phase and clear,coaxial=coaxial,phase=phase,clear=clear,
                sun=s,planet=p,ring=r,module_mm=m,carrier_radius_mm=(s+p)*m/2,
                ring_mesh_radius_mm=(r-p)*m/2 if r>p else None,
                ring_pitch_difference_mm=(r-p)*m/2,radial_error_mm=(r-s-2*p)*m/2,
                planet_tip_diameter_mm=(p+2)*m,sun_orientation=str(base),
                ring_orientation=str(ring_orientation%F(1,r)),holes=holes,pairs=pairs,
                worst=min(pairs,key=lambda q:q["tip_gap_mm"],default=None))


def candidates(s,p,r,m,angles,hole):
    if not 1 <= hole <= len(angles):
        raise ValueError("要移动的孔号超出输入范围")
    fixed = angles[:hole-1]+angles[hole:]
    if s+2*p != r:
        return [], "齿数失配，移孔无法解决"
    if not fixed:
        return [], "只有一孔，任意角位均相容"
    anchor = fixed[0]
    fixed_ids = [i for i in range(1,len(angles)+1) if i!=hole]
    conflicts = []
    for (i,a),(j,b) in itertools.combinations(zip(fixed_ids,fixed),2):
        residue = ((s+r)*(b-a))%1
        _,gap,state = clearance(s,p,m,a,b)
        reasons = []
        if residue:
            reasons.append(f"相位余数 {residue} 齿")
        if state!="分离":
            reasons.append(f"{state}，净距 {gap:+.9g} mm")
        if reasons:
            conflicts.append(f"固定孔 {i}–{j}："+"，".join(reasons))
    if conflicts:
        return [], "；".join(conflicts)
    result = []
    for k in range(s+r):
        a = (anchor+F(k,s+r)) % 1
        gaps = [clearance(s,p,m,a,b) for b in fixed]
        if all(q[2]=="分离" for q in gaps):
            change = (a-angles[hole-1]+F(1,2)) % 1-F(1,2)
            result.append(dict(turn=str(a),delta=str(change),moving_tip_gap_mm=min(q[1] for q in gaps)))
    result.sort(key=lambda q:(abs(F(q["delta"])), F(q["turn"])))
    return result, "按最短转角排序" if result else "整圈格点全部被齿顶圆排除"


def balanced_layout(s,p,r,m,anchor,count):
    """Maximum achievable minimum tip gap on the common phase grid."""
    if s+2*p!=r:
        raise ValueError("重排前须满足同轴关系 R=S+2P。请先运行普通核对查看齿数偏差")
    if not 1<=count<=12:
        raise ValueError("重排需要 1 至 12 个孔")
    grid=s+r
    indices=[i*grid//count for i in range(count)]
    turns=[(anchor+F(k,grid))%1 for k in indices]
    intervals=[b-a for a,b in zip(indices,indices[1:]+[grid])]
    step=next((k for k in range(1,grid//2+1)
               if clearance(s,p,m,F(0),F(k,grid))[2]=="分离"),None)
    result=evaluate(s,p,r,m,turns)
    result["layout"]=dict(grid=grid,anchor=str(anchor),interval_ticks=intervals,
                          max_min_ticks=min(intervals) if count>1 else None,
                          first_separated_ticks=step,capacity=grid//step if step else 1,
                          best_min_gap_mm=(result["worst"]["tip_gap_mm"] if count>1 else None))
    return result
