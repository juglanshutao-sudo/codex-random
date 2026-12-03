"""Bounded completion by signed alignment. Rules are append-only."""
from spec import specification


def orient(a, b, ranks):
    def key(w):
        return len(w), tuple(ranks[c] for c in w)
    return (a, b) if key(a) > key(b) else (b, a)


def overlaps(rules):
    for i, (a, _) in enumerate(rules):
        for j in range(i, len(rules)):
            b = rules[j][0]
            for delta in range(1 if i == j else 1-len(b), len(a)):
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


def complete(raw):
    inp = specification(raw)
    limits = inp["limits"]
    ranks = {c: n for n, c in enumerate(inp["alphabet"])}
    rules, entries = [], []

    def add(pair, kind, index):
        rules.append(pair)
        entries.append({"lhs": pair[0], "rhs": pair[1], kind: index})

    for n, (a, b) in enumerate(inp["equations"], 1):
        pair = orient(a, b, ranks)
        if a != b and pair not in rules:
            add(pair, "equation", n)

    rounds = []
    peaks = steps = additions = 0
    while True:
        visits = []
        record = {"visits": visits}
        rounds.append(record)
        for peak in overlaps(rules):
            if peaks == limits["peaks"]:
                record.update(stop="peaks", pending=peak)
                break
            peaks += 1
            ends = [substitute(peak["word"], arm, rules) for arm in peak["arms"]]
            traces = [[], []]
            visits.append({**peak, "traces": traces, "ends": ends})
            for i in range(2):
                trace, ends[i], done = normalize(ends[i], rules, limits["steps"] - steps)
                traces[i] = trace
                steps += len(trace)
                if not done:
                    record["stop"] = "steps"
                    break
            if "stop" in record:
                break
            if ends[0] == ends[1]:
                continue
            pair = orient(*ends, ranks)
            if additions == limits["new_rules"]:
                record["stop"] = "new_rules"
            elif len(pair[0]) > limits["rule_length"]:
                record["stop"] = "rule_length"
            else:
                record["stop"] = "add"
                add(pair, "round", len(rounds))
                additions += 1
            break
        else:
            record["stop"] = "closed"
        if record["stop"] != "add":
            break

    status = "closed" if record["stop"] == "closed" else "budget"
    queries = []
    for w in inp["words"]:
        trace, end, done = normalize(w, rules, limits["query_steps"])
        label = ("canonical" if status == "closed" else "irreducible") if done else "paused"
        queries.append({"word": w, "trace": trace, "end": end, "status": label})
    return {"format": "overlap-forge/1", "input": inp, "status": status,
            "reason": record["stop"], "rules": entries, "rounds": rounds,
            "used": {"new_rules": additions, "peaks": peaks, "steps": steps}, "queries": queries}
