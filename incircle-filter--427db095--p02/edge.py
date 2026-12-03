"""Local Delaunay diagonal decisions around adjacent input floats."""
import math
from collections import Counter

from predicates import baseline, filtered, integers, oracle, orientation_terms, sign


def eligible(points):
    """The candidate diagonals AC and BD must cross strictly in their interiors."""
    a,b,c,d = integers(points)

    def orient(p,q,r):
        left,right = orientation_terms((p,q,r))
        return sign(left-right)

    return orient(a,c,b)*orient(a,c,d) < 0 and orient(b,d,a)*orient(b,d,c) < 0


def action(label, can_flip):
    if not can_flip:
        return "ineligible"
    return {"inside":"flip", "outside":"keep", "on":"tie"}.get(label, "unavailable")


def probe(pts):
    can_flip = eligible(pts)
    trace = {}
    fast = baseline(pts)
    checked, stages = filtered(pts, trace=trace)
    truth = oracle(pts)
    return dict(eligible=can_flip, baseline=action(fast.label,can_flip),
                filtered=action(checked.label,can_flip), oracle=action(truth.label,can_flip),
                baseline_label=fast.label, filtered_label=checked.label, oracle_label=truth.label,
                exact_stages=stages, certificates=trace)


def edge_walk(points, axis, steps):
    if not 0 <= steps <= 4096:
        raise ValueError("edge-walk steps must be 0..4096")
    axis_id = {"x":0,"y":1}[axis]
    start = points[3][axis_id]
    samples = [(0,start)]
    for stride in (-1,1):
        v = start
        for distance in range(1,steps+1):
            v = math.nextafter(v, stride*math.inf)
            if not math.isfinite(v):
                raise ValueError("edge-walk reached a nonfinite coordinate")
            samples.append((stride*distance,v))
    rows = []
    for k,v in sorted(samples):
        query = list(points[3])
        query[axis_id] = v
        result = probe([*points[:3],query])
        rows.append(dict(step=k, query_hex=[n.hex() for n in query], **result))
    return dict(axis=axis, steps=steps, current_diagonal="AC",
                input_hex=[[v.hex() for v in pt] for pt in points],
                summary=dict(samples=len(rows),
                             baseline_action_errors=sum(r["baseline"] != r["oracle"] for r in rows),
                             filtered_action_errors=sum(r["filtered"] != r["oracle"] for r in rows),
                             filtered_label_errors=sum(r["filtered_label"] != r["oracle_label"] for r in rows),
                             exact_stage_cases=sum(bool(r["exact_stages"]) for r in rows),
                             oracle_actions=Counter(r["oracle"] for r in rows)),
                rows=rows)
