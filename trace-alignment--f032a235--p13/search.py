"""Implicit-product Dijkstra. Each queue entry refers to a marking and a log cursor."""
from heapq import heappop, heappush
from itertools import count

from model import digest, require, whole


def outgoing(net, events, state):
    cursor, marking = state
    next_label = events[cursor][1] if cursor < len(events) else None
    for tr in net.transitions:
        if any(have < need for have, need in zip(marking, tr.pre)):
            continue
        following = tuple(have - need + give for have, need, give in zip(marking, tr.pre, tr.post))
        if tr.label is not None and tr.label == next_label:
            yield (cursor + 1, following), "sync", tr
        kind = "tau" if tr.label is None else "model"
        yield (cursor, following), kind, tr
    if next_label is not None:
        yield (cursor + 1, marking), "log", None


def witness(net, events, parent, state):
    steps = []
    while state in parent:
        prev, kind, tr = parent[state]
        cursor, before = prev[:2]
        event = events[cursor] if state[0] != cursor else None
        steps.append(dict(kind=kind, cost=net.costs[kind], transition=tr.id if tr else None,
                          label=tr.label if tr else None, cursor=cursor, before=list(before),
                          after=list(state[1]), event=list(event) if event else None))
        state = prev
    steps.reverse()
    return steps


def align(net, case, events, limit):
    require(whole(limit, 1), "state limit must be positive")
    start, goal = (0, net.initial), (len(events), net.final)
    serial = count()
    queue = [(0, next(serial), start)]
    best, settled, parent = {start: 0}, {}, {}

    def result(status, **fields):
        return dict(case=case, trace_sha256=digest([case, events]), status=status,
                    states_seen=len(best), states_settled=len(settled), **fields)

    while queue:
        d, _, state = heappop(queue)
        if best[state] != d:
            continue
        settled[state] = d
        if state == goal:
            steps = witness(net, events, parent, goal)
            lower = [[i, list(m), c] for (i, m), c in settled.items() if c < d]
            return result("optimal", cost=d, steps=steps,
                          deviations=[i for i, s in enumerate(steps, 1) if s["kind"] in ("log", "model")],
                          lower_bound=lower)
        for nxt, kind, tr in outgoing(net, events, state):
            alt = d + net.costs[kind]
            if nxt in best and alt >= best[nxt]:
                continue
            if nxt not in best and len(best) == limit:
                return result("budget")
            best[nxt] = alt
            parent[nxt] = state, kind, tr
            heappush(queue, (alt, next(serial), nxt))
    return result("unreachable", closed=[[i, list(m)] for i, m in settled])
