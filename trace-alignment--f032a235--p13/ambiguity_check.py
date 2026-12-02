"""Verify the alternative witness or its absence using no search routines."""
from collections import Counter

from checker import fire, replay, same
from model import exact_keys, require, whole


def deviations(item):
    keys = []
    for step in item["steps"]:
        if step["kind"] == "model":
            keys.append(("model", step["label"]))
        elif step["kind"] == "log":
            keys.append(("log", step["event"][0]))
    return Counter(keys)


def verify_alternative(net, events, primary, result):
    require(isinstance(result, dict), "invalid alternative report")
    status = result.get("status")
    require(status in ("alternative", "exhausted", "budget"), "invalid alternative status")
    common = "case optimal_cost status states_seen"
    exact_keys(result, common + {"alternative":" witness", "exhausted":" potential", "budget":""}[status],
               "alternative report")
    cost = primary["cost"]
    require(result["case"] == primary["case"] and same(result["optimal_cost"], cost)
            and whole(result["states_seen"], 1), "invalid primary or state count")
    if status == "budget":
        return "incomplete"
    ref = deviations(primary)
    if status == "alternative":
        alt = result["witness"]
        exact_keys(alt, "cost steps deviations", "alternative witness")
        replay(net, events, alt)
        require(same(alt["cost"], cost), "alternative not equally optimal")
        require(deviations(alt) != ref, "same deviation multiset")
        return status
    keys = sorted(ref)
    capacity = tuple(ref[key] for key in keys)
    index = {key:i for i, key in enumerate(keys)}
    values = {}
    rows = result["potential"]
    require(isinstance(rows, list) and len(rows) == result["states_seen"], "invalid proof size")
    for row in rows:
        require(isinstance(row, list) and len(row) == 4, "invalid proof row")
        i, marking, remaining, d = row
        require(whole(i) and i <= len(events) and isinstance(marking, list)
                and len(marking) == len(net.places) and all(whole(v) for v in marking)
                and whole(d) and d <= cost, "invalid proof state")
        if remaining is not None:
            require(isinstance(remaining, list) and len(remaining) == len(keys)
                    and all(whole(a) and a <= b for a, b in zip(remaining, capacity)),
                    "invalid remaining counts")
            remaining = tuple(remaining)
        state = i, tuple(marking), remaining
        require(state not in values, "duplicate proof state")
        require(state[:2] != (len(events), net.final) or remaining == (0,)*len(keys),
                "accepting alternative goal in potential")
        values[state] = d
    require(values.get((0, net.initial, capacity)) == 0, "missing proof origin")

    def edges(i, marking):
        if i < len(events):
            yield i + 1, marking, ("log", events[i][0]), "log"
        for tr in net.transitions:
            dest = fire(marking, tr)
            if dest is None:
                continue
            if tr.label is None:
                yield i, dest, None, "tau"
            else:
                yield i, dest, ("model", tr.label), "model"
                if i < len(events) and events[i][1] == tr.label:
                    yield i + 1, dest, None, "sync"

    for (i, m, remaining), d in values.items():
        for j, dest, key, kind in edges(i, m):
            nxt = remaining
            if key is not None and remaining is not None:
                if key in index and remaining[index[key]]:
                    counts = list(remaining)
                    counts[index[key]] -= 1
                    nxt = tuple(counts)
                else:
                    nxt = None
            require(values.get((j, dest, nxt), cost+1) <= d + net.costs[kind],
                    "open proof edge or invalid lower bound")
    return status
