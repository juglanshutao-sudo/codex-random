"""Serial schedule generation and separately implemented timetable audit."""
import random

from model import integer, threshold_value

RULES = ("tail", "successors", "scarce", "switch", "random")


def schedule(p, rule, threshold=4, seed=None, trace=False):
    if rule not in RULES:
        raise ValueError("unknown priority rule")
    threshold_value(threshold)
    threshold_num, threshold_den = threshold.as_integer_ratio()
    n = len(p.ids)
    ranks = sorted(range(n), key=p.ids.__getitem__)
    if seed is not None or rule == "random":
        random.Random(0 if seed is None else seed).shuffle(ranks)
    rank = {j: i for i, j in enumerate(ranks)}
    start = [-1] * n
    finish = [-1] * n
    load = [[0] * p.horizon for _ in p.cap]
    remaining = set(range(n))
    log = []
    while remaining:
        ready = [i for i in remaining if all(finish[j] >= 0 for j in p.pred[i])]
        totals = [sum(p.demand[i][r] for i in ready) for r in range(len(p.cap))]
        r = 0
        for candidate in range(1, len(p.cap)):
            if totals[candidate] * p.cap[r] > totals[r] * p.cap[candidate]:
                r = candidate
        branch = rule
        if rule == "switch":
            branch = "scarce" if totals[r] * threshold_den >= threshold_num * p.cap[r] else "tail"

        def priority(i):
            if branch == "tail":
                return -p.tail[i], rank[i]
            if branch == "successors":
                return -p.followers[i], rank[i]
            if branch == "scarce":
                return -p.demand[i][r], -p.tail[i], rank[i]
            return (rank[i],)

        i = min(ready, key=priority)
        release = max((finish[j] for j in p.pred[i]), default=0)
        t = release
        requirements = [(load[k], c - d) for k, (c, d) in enumerate(zip(p.cap, p.demand[i])) if d]
        while True:
            clash = next((tick for tick in range(t, t + p.dur[i])
                          if any(line[tick] > limit for line, limit in requirements)), None)
            if clash is None:
                break
            t = clash + 1
        start[i] = t
        finish[i] = t + p.dur[i]
        for k, units in enumerate(p.demand[i]):
            if units:
                for tick in range(t, finish[i]):
                    load[k][tick] += units
        remaining.remove(i)
        if trace:
            log.append(dict(job=p.ids[i], eligible=sorted(p.ids[j] for j in ready),
                            branch=branch, pressure=totals[r] / p.cap[r], resource=p.resources[r],
                            pressure_units=totals[r], resource_capacity=p.cap[r],
                            precedence_release=release, start=t, finish=finish[i]))
    end = max(finish)
    result = dict(rule=rule, threshold=threshold, seed=seed, lower_bound=p.bound,
                  makespan=end, start=dict(zip(p.ids, start)),
                  load={k: line[:end] for k, line in zip(p.resources, load)})
    if trace:
        result["decisions"] = log
    return result


def audit(p, result):
    """Reconstruct occupancy with start/end differences independently of insertion."""
    if not isinstance(result, dict):
        raise ValueError("schedule must be an object")
    starts = result.get("start")
    if not isinstance(starts, dict) or set(starts) != set(p.ids):
        raise ValueError("start map must contain exactly the project tasks")
    s = [integer(starts[k], 0, f"{k} start") for k in p.ids]
    end = max(t + d for t, d in zip(s, p.dur))
    if integer(result.get("makespan"), 1, "makespan") != end:
        raise ValueError("makespan mismatch")
    profile = result.get("load")
    if not isinstance(profile, dict) or set(profile) != set(p.resources):
        raise ValueError("resource profile mismatch")
    for i, prev in enumerate(p.pred):
        if any(s[i] < s[j] + p.dur[j] for j in prev):
            raise ValueError(f"precedence violation at {p.ids[i]}")
    for r, cap in enumerate(p.cap):
        resource = p.resources[r]
        line = profile[resource]
        if not isinstance(line, list) or len(line) != end:
            raise ValueError(f"load length mismatch for {resource}")
        changes = [0] * (end + 1)
        for i, t in enumerate(s):
            changes[t] += p.demand[i][r]
            changes[t + p.dur[i]] -= p.demand[i][r]
        used = 0
        for t, claimed in enumerate(line):
            used += changes[t]
            if used > cap:
                raise ValueError(f"capacity exceeded: {resource} at {t}")
            if type(claimed) is not int or claimed != used:
                raise ValueError(f"load mismatch: {resource} at {t}")
    if integer(result.get("lower_bound"), 1, "lower_bound") != p.bound or p.bound > end:
        raise ValueError("lower bound mismatch")
    return end
