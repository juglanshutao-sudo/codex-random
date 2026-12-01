"""Finite, fixed-phase processor demand. Independent of scheduling decisions."""
from itertools import groupby

from engine import validate


def interval(spec, start, end, costs=None):
    """Count periodic jobs with release >= start and absolute deadline <= end."""
    if not 0 <= start < end <= spec["horizon"]:
        raise ValueError(f"interval must satisfy 0 <= start < end <= {spec['horizon']}")
    rows = []
    for task in sorted(spec["tasks"], key=lambda t: t["id"]):
        offset = task.get("offset", 0)
        period = task["period"]
        first = max(0, (start - offset + period - 1) // period)
        last = (end - task["deadline"] - offset) // period
        if first <= last:
            cost = (costs or {}).get(task["id"], task["execution"])
            count = last - first + 1
            rows.append(dict(task=task["id"], first=first+1, last=last+1, count=count,
                             cost=cost, demand=count*cost))
    demand = sum(row["demand"] for row in rows)
    return dict(start=start, end=end, demand=demand, capacity=end-start, excess=demand-(end-start), rows=rows)


class FiniteDemand:
    """Sweep deadline groups and maximize a + demand([a,b]) over releases a."""
    def __init__(self, spec, through=None):
        validate(spec)
        self.spec = spec
        self.through = spec["horizon"] if through is None else through
        if not 0 <= self.through <= spec["horizon"]:
            raise ValueError(f"through must be in [0, {spec['horizon']}]")
        jobs = []
        for task in spec["tasks"]:
            for release in range(task.get("offset", 0), self.through - task["deadline"] + 1, task["period"]):
                jobs.append((release + task["deadline"], release, task["id"], task["execution"]))
        self.jobs = sorted(jobs)
        self.releases = sorted({r for _,r,_,_ in jobs})
        self.leaf_count = 1 << (len(self.releases)-1).bit_length() if self.releases else 1
        self.leaves = {release: self.leaf_count+i for i,release in enumerate(self.releases)}

    def first(self, costs=None):
        # Each node stores subtree work, and (best score, latest winning start).
        # An active start in the left child includes *all* work in the right.
        size = self.leaf_count * 2
        work = [0] * size
        best = [None] * size
        costs = costs or {}
        for due, group in groupby(self.jobs, key=lambda j: j[0]):
            for _, release, name, default_cost in group:
                cost = costs.get(name, default_cost)
                if not cost:
                    continue
                node = self.leaves[release]
                work[node] += cost
                best[node] = (release + work[node], release)
                node //= 2
                while node:
                    left, right = node*2, node*2+1
                    work[node] = work[left] + work[right]
                    candidate = best[left]
                    if candidate is not None:
                        candidate = (candidate[0]+work[right], candidate[1])
                    if best[right] is not None and (candidate is None or best[right] > candidate):
                        candidate = best[right]
                    best[node] = candidate
                    node //= 2
            if best[1] and best[1][0] > due:
                return interval(self.spec, best[1][1], due, costs)
        return None

    def budget(self, name):
        task = next((t for t in self.spec["tasks"] if t["id"] == name), None)
        if task is None:
            raise ValueError(f"unknown task {name!r}")
        base = self.first({name: 0})
        if base is not None:
            return dict(status="other_overload", limit=None, witness=base)
        if task.get("offset", 0) + task["deadline"] > self.through:
            return dict(status="no_deadline", limit=None, witness=None)
        # C=0 passes. C=D+1 necessarily overfills the task's own first window.
        lo, hi = 0, task["deadline"]+1
        while hi - lo > 1:
            mid = (lo + hi)//2
            if self.first({name: mid}) is None:
                lo = mid
            else:
                hi = mid
        return dict(status="bounded", limit=lo, witness=self.first({name: hi}))
