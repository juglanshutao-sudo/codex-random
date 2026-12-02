"""Measure survivor displacement after deleting a complete station."""
from dataclasses import dataclass
from fractions import Fraction
from math import isfinite

TOL = Fraction(1,10**12)


@dataclass(frozen=True)
class Station:
    x: float
    total: Fraction
    weight: int


def stations(observations):
    groups = {}
    for x,y in observations:
        if not (isfinite(x) and isfinite(y)):
            raise ValueError("all coordinates and responses must be finite")
        total, count = groups.get(x,(0,0))
        groups[x] = total + Fraction(y), count + 1
    if len(groups) < 2:
        raise ValueError("influence needs at least two distinct stations")
    return [Station(x,*groups[x]) for x in sorted(groups)]


@dataclass
class Pool:
    start: int
    end: int
    total: Fraction
    weight: int

    @property
    def mean(self):
        return self.total / self.weight


def solve(points):
    """Return an exact fit and maximal constant pools; indices are half-open."""
    pools = []
    for i, station in enumerate(points):
        current = Pool(i,i+1,station.total,station.weight)
        while pools and pools[-1].total*current.weight >= current.total*pools[-1].weight:
            left = pools.pop()
            current = Pool(left.start,current.end,left.total+current.total,left.weight+current.weight)
        pools.append(current)
    fitted = []
    for block in pools:
        fitted.extend([block.mean] * (block.end-block.start))
    return fitted,pools


def numbers(value):
    """Display binary64 approximations, preserving extreme values by ratio."""
    try:
        v = float(value)
        if v or not value:
            return v
    except OverflowError:
        pass
    return str(value)


def evaluate(points, *, keep_details=None):
    """Retain the survivor matrix only for the requested deletion indices."""
    full, pools = solve(points)
    group_at = [b for b in pools for _ in range(b.start,b.end)]
    result = []
    for deleted in range(len(points)):
        pool = group_at[deleted]
        other = [i for i in range(len(points)) if i != deleted]
        global_fit,_ = solve([points[i] for i in other])
        inside = [i for i in range(pool.start,pool.end) if i != deleted]
        local_values,_ = solve([points[i] for i in inside])
        local = full.copy()
        for i,v in zip(inside,local_values):
            if pool.start:
                v = max(v,full[pool.start-1])
            if pool.end < len(points):
                v = min(v,full[pool.end])
            local[i] = v
        changes = []
        for i,g in zip(other,global_fit):
            changes.append((i, full[i],g,local[i]))
        score = max(abs(g-f) for _,f,g,_ in changes)
        rival = max(abs(l-f) for _,f,_,l in changes)
        error = max(abs(g-l) for _,_,g,l in changes)
        changed = [i for i,f,g,_ in changes if f != g]
        result.append(dict(i=deleted, pool=pool, changes=(changes if keep_details is None or deleted in keep_details else ()), score=score,
                           local_score=rival, error=error, changed=len(changed),
                           outside=sum(i<pool.start or i>=pool.end for i in changed),
                           radius=max((abs(i-deleted) for i in changed),default=0)))
    return result


def winners(results, key):
    top = max(r[key] for r in results)
    return [r["i"] for r in results if top-r[key] <= TOL]


def ranking(points, detail=None, *, summary_only=False):
    if detail is not None and summary_only:
        raise ValueError("choose station details or rank summary")
    requested = set() if summary_only else None
    if detail is not None:
        requested = {i for i,p in enumerate(points) if p.x==detail}
        if not requested:
            raise ValueError("requested station not in observed coordinates")
    rows = evaluate(points,keep_details=requested)
    top = set(winners(rows,"score"))
    ranks = []
    for r in sorted(rows,key=lambda r:(-r["score"],points[r["i"]].x)):
        i = r["i"]
        pool = r["pool"]
        item = dict(deleted=points[i].x, removed_observations=points[i].weight,
                    original_pool=[points[pool.start].x,points[pool.end-1].x],
                    maximum_displacement=numbers(r["score"]), maximum_within_tolerance=i in top,
                    tied_maximum=i in top and len(top)>1,
                    local_maximum_displacement=numbers(r["local_score"]),
                    local_maximum_error=numbers(r["error"]),
                    changed_survivors=r["changed"],outside_original_pool=r["outside"],
                    furthest_steps=r["radius"])
        if r["changes"]:
            item["survivors"]=[dict(x=points[j].x,before=numbers(f),after=numbers(g),
                                    local=numbers(l),signed_change=numbers(g-f))
                               for j,f,g,l in r["changes"]]
        ranks.append(item)
    return dict(protocol="station-influence/1",tolerance=float(TOL),station_count=len(points),ranking=ranks)
