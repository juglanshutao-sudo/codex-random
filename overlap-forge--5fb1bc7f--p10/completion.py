"""Bounded completion by signed alignment. Rules are append-only."""
from copy import deepcopy

from checker import UNBOUND, verify
from spec import require, specification


def orient(a, b, ranks):
    def key(w):
        return len(w), tuple(ranks[c] for c in w)
    return (a, b) if key(a) > key(b) else (b, a)


def overlaps(rules, start=None):
    # start is an inclusive (rule index, rule index, signed displacement) cursor.
    # Jump directly to its pair and offset when reopening a verified round.
    first_i, first_j, first_delta = start if start is not None else (0, 0, None)
    for i in range(first_i, len(rules)):
        a = rules[i][0]
        for j in range(first_j if i == first_i else i, len(rules)):
            b = rules[j][0]
            delta0 = 1 if i == j else 1 - len(b)
            if first_delta is not None and (i, j) == (first_i, first_j):
                delta0 = first_delta
            for delta in range(delta0, len(a)):
                lo, hi = max(0, delta), min(len(a), delta+len(b))
                if a[lo:hi] != b[lo-delta:hi-delta]:
                    continue
                left, right = max(-delta, 0), max(delta, 0)
                host = b[:left] + a + b[hi-delta:]
                yield {"word": host, "arms": [[i+1, left], [j+1, right]]}


def substitute(w, step, rules):
    idx, pos = step
    a, b = rules[idx-1]
    return w[:pos] + b + w[pos+len(a):]


def normalize(w, rules, allowance):
    path = []
    while True:
        first = None
        for idx, (a, _) in enumerate(rules, 1):
            pos = w.find(a)
            if pos >= 0 and (first is None or pos < first[0]):
                first = pos, idx
        if first is None:
            return path, w, True
        if len(path) == allowance:
            return path, w, False
        pos, idx = first
        step = [idx, pos]
        path.append(step)
        w = substitute(w, step, rules)


def peak_cursor(peak, after=False):
    (i, x), (j, y) = peak["arms"]
    return i-1, j-1, y-x+int(after)


def advance(inp, entries, rounds, used, cursor=None, active=None):
    """Extend one verified history in place. active is an already charged peak."""
    limits = inp["limits"]
    ranks = {c: n for n, c in enumerate(inp["alphabet"])}
    rules = [(r["lhs"], r["rhs"]) for r in entries]

    while True:
        record = rounds[-1]
        stream = overlaps(rules, cursor)
        while True:
            if active is None:
                peak = next(stream, None)
                if peak is None:
                    record["stop"] = "closed"
                    break
                if used["peaks"] == limits["peaks"]:
                    record.update(stop="peaks", pending=peak)
                    break
                used["peaks"] += 1
                ends = [substitute(peak["word"], arm, rules) for arm in peak["arms"]]
                active = {**peak, "traces": [[], []], "ends": ends}
                record["visits"].append(active)

            # The two current endpoints and their paths may include work already
            # certified at a step boundary. Extend only the remaining suffixes.
            ends = active["ends"]
            for side in range(2):
                tail, ends[side], done = normalize(ends[side], rules, limits["steps"] - used["steps"])
                active["traces"][side].extend(tail)
                used["steps"] += len(tail)
                if not done:
                    break
            if not done:
                record["stop"] = "steps"
                break
            if ends[0] == ends[1]:
                active = None
                continue
            lhs, rhs = orient(*ends, ranks)
            if used["new_rules"] == limits["new_rules"]:
                record["stop"] = "new_rules"
            elif len(lhs) > limits["rule_length"]:
                record["stop"] = "rule_length"
            else:
                record["stop"] = "add"
                entries.append({"lhs": lhs, "rhs": rhs, "round": len(rounds)})
                rules.append((lhs, rhs))
                used["new_rules"] += 1
            break
        if record["stop"] != "add":
            break
        rounds.append({"visits": []})
        cursor = active = None

    status = "closed" if record["stop"] == "closed" else "budget"
    queries = []
    for w in inp["words"]:
        trace, end, done = normalize(w, rules, limits["query_steps"])
        label = ("canonical" if status == "closed" else "irreducible") if done else "paused"
        queries.append({"word": w, "trace": trace, "end": end, "status": label})
    return {"format": "overlap-forge/1", "input": inp, "status": status,
            "reason": record["stop"], "rules": entries, "rounds": rounds,
            "used": used, "queries": queries}


def complete(raw):
    inp = specification(raw)
    ranks = {c: n for n, c in enumerate(inp["alphabet"])}
    entries, seen = [], set()
    for n, (a, b) in enumerate(inp["equations"], 1):
        pair = orient(a, b, ranks)
        if a != b and pair not in seen:
            entries.append({"lhs": pair[0], "rhs": pair[1], "equation": n})
            seen.add(pair)
    return advance(inp, entries, [{"visits": []}], {"new_rules": 0, "peaks": 0, "steps": 0})


def resume(report, overrides, against=UNBOUND):
    verify(report, against)
    require(report["status"] == "budget", "报告已闭合，无待续跑的补全断点")
    old = specification(report["input"])
    require(isinstance(overrides, dict), "续跑预算须为对象")
    inp = specification({**old, "limits": {**old["limits"], **overrides}})
    limits = inp["limits"]
    require(all(limits[k] >= v for k, v in old["limits"].items()), "续跑总预算不可降低")
    reason = report["reason"]
    require(limits[reason] > old["limits"][reason], f"须提高触发断点的总预算 {reason}")

    rounds = deepcopy(report["rounds"])
    last = rounds[-1]
    last.pop("stop")
    active = None
    if reason == "peaks":
        cursor = peak_cursor(last.pop("pending"))
    else:
        active = last["visits"][-1]
        cursor = peak_cursor(active, after=True)
    return advance(inp, deepcopy(report["rules"]), rounds, report["used"].copy(), cursor, active)
