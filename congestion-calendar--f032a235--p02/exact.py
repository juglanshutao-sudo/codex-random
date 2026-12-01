"""Small-instance exhaustive topological-order oracle, with independent interval placement."""
from model import integer


def solve(p, budget=50000):
    integer(budget, 1, "node budget")
    if len(p.ids) > 14:
        raise ValueError("exact enumeration supports up to 14 tasks")
    # The completely serial topological sequence is always a feasible upper bound.
    best_start = []
    cursor = 0
    for d in p.dur:
        best_start.append(cursor)
        cursor += d
    upper = cursor
    nodes = 0
    stopped = False
    s = {}
    f = {}

    def placement(i):
        release = max((f[j] for j in p.pred[i]), default=0)
        choices = sorted({release, *(v for v in f.values() if v >= release)})
        for t in choices:
            # Occupancy can increase only at a scheduled start inside the interval.
            checks = {t, *(v for v in s.values() if t < v < t + p.dur[i])}
            if all(p.demand[i][r] + sum(p.demand[j][r] for j in s if s[j] <= u < f[j])
                   <= c for u in checks for r, c in enumerate(p.cap)):
                return t
        raise AssertionError("last finish must be feasible")

    def search():
        nonlocal nodes, stopped, upper, best_start
        if upper == p.bound or stopped:
            return
        if nodes == budget:
            stopped = True
            return
        nodes += 1
        if len(s) == len(p.ids):
            upper = max(f.values())
            best_start = [s[i] for i in range(len(p.ids))]
            return
        for i in range(len(p.ids)):
            if i in s or not all(j in s for j in p.pred[i]):
                continue
            t = placement(i)
            if t + p.tail[i] >= upper:
                continue
            s[i], f[i] = t, t + p.dur[i]
            # Descending the tree may shrink the incumbent below an older finish.
            if max(f.values()) < upper:
                search()
            del s[i], f[i]
            if stopped or upper == p.bound:
                break

    search()
    proven = upper == p.bound or not stopped
    return dict(proven=proven, lower=upper if proven else p.bound, upper=upper,
                nodes=nodes, budget=budget, start=dict(zip(p.ids, best_start)))
