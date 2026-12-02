"""Look for an optimal path with different missing labels or skipped event IDs."""
from collections import Counter
from heapq import heappop, heappush
from itertools import count

from checker import replay, same
from model import require, whole
from search import outgoing, witness


def deviation(kind, event, transition_label):
    if kind == "log":
        return ("log", event[0])
    if kind == "model":
        return ("model", transition_label)
    return None


def signature(steps):
    counts = Counter(deviation(s["kind"], s["event"], s["label"]) for s in steps)
    counts.pop(None, None)
    return counts


def spend(remaining, index, key):
    # None means the path has already exceeded the reference multiset.
    if remaining is None or key is None:
        return remaining
    pos = index.get(key)
    if pos is None or remaining[pos] == 0:
        return None
    return remaining[:pos] + (remaining[pos] - 1,) + remaining[pos+1:]


def find(net, events, item, limit):
    require(whole(limit, 1), "state limit must be positive")
    reference = signature(item["steps"])
    index = {key: i for i, key in enumerate(sorted(reference))}
    initial = tuple(reference[key] for key in index)
    start = (0, net.initial, initial)
    serial = count()
    queue = [(0, next(serial), start)]
    best, parent = {start: 0}, {}
    base = dict(case=item["case"], optimal_cost=item["cost"])
    while queue:
        cost, _, state = heappop(queue)
        if best[state] != cost:
            continue
        i, marking, remaining = state
        if (i, marking) == (len(events), net.final) and (remaining is None or any(remaining)):
            steps = witness(net, events, parent, state)
            alt = dict(cost=cost, steps=steps, deviations=[
                j for j, s in enumerate(steps, 1) if s["kind"] in ("model", "log")])
            return dict(base, status="alternative", witness=alt, states_seen=len(best))
        for dest, kind, tr in outgoing(net, events, (i, marking)):
            distance = cost + net.costs[kind]
            if distance > item["cost"]:
                continue
            event = events[i] if kind == "log" else None
            key = deviation(kind, event, tr.label if tr else None)
            nxt = (*dest, spend(remaining, index, key))
            if distance >= best.get(nxt, item["cost"]+1):
                continue
            if nxt not in best and len(best) >= limit:
                return dict(base, status="budget", states_seen=len(best))
            best[nxt], parent[nxt] = distance, (state, kind, tr)
            heappush(queue, (distance, next(serial), nxt))
    return dict(base, status="exhausted", states_seen=len(best))


def verify_alternative(net, events, primary, result):
    require(result["case"] == primary["case"] and same(result["optimal_cost"], primary["cost"]),
            "different primary case or cost")
    alt = result["witness"]
    replay(net, events, alt)
    require(same(alt["cost"], primary["cost"]), "alternative not equally optimal")
    require(signature(alt["steps"]) != signature(primary["steps"]), "same deviation multiset")
