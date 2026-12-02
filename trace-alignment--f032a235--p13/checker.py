"""Checks primal and dual witnesses without importing the search implementation."""
from model import digest, exact_keys, require, whole


def same(a, b):
    # JSON equality with distinct types: True and 1, or 0.0 and 0, differ.
    return digest(a) == digest(b)


def fire(marking, tr):
    remaining = list(marking)
    for p, needed in enumerate(tr.pre):
        remaining[p] -= needed
        if remaining[p] < 0:
            return None
    for p, produced in enumerate(tr.post):
        remaining[p] += produced
    return tuple(remaining)


def adjacent(net, events, state):
    i, marking = state
    if i < len(events):
        yield (i + 1, marking), net.costs["log"]
    for tr in net.transitions:
        dest = fire(marking, tr)
        if dest is None:
            continue
        if tr.label is None:
            yield (i, dest), net.costs["tau"]
        else:
            yield (i, dest), net.costs["model"]
            if i < len(events) and events[i][1] == tr.label:
                yield (i + 1, dest), net.costs["sync"]


def replay(net, events, item):
    i, marking, total = 0, net.initial, 0
    deviations = []
    require(isinstance(item["steps"], list), "steps must be a list")
    for n, step in enumerate(item["steps"], 1):
        where = f"step {n}"
        exact_keys(step, "kind cost transition label cursor before after event", where)
        kind = step["kind"]
        require(isinstance(kind, str) and kind in net.costs, f"{where}: unknown move")
        require(same(step["before"], list(marking)) and same(step["cursor"], i),
                f"{where}: marking/cursor mismatch")
        tr = None
        if kind == "log":
            require(step["transition"] is None and step["label"] is None, f"{where}: spurious model move")
        else:
            require(isinstance(step["transition"], str) and step["transition"] in net.by_id,
                    f"{where}: unknown transition")
            tr = net.by_id[step["transition"]]
            require(step["label"] == tr.label and ((tr.label is None) == (kind == "tau")),
                    f"{where}: transition visibility/label mismatch")
            marking = fire(marking, tr)
            require(marking is not None, f"{where}: transition disabled")
        if kind in ("sync", "log"):
            require(i < len(events) and same(step["event"], list(events[i])), f"{where}: event mismatch")
            require(kind == "log" or tr.label == events[i][1], f"{where}: incompatible sync")
            i += 1
        else:
            require(step["event"] is None, f"{where}: model move cannot consume event")
        require(same(step["after"], list(marking)), f"{where}: incorrect resulting marking")
        require(same(step["cost"], net.costs[kind]), f"{where}: cost mismatch")
        total += step["cost"]
        if kind in ("model", "log"):
            deviations.append(n)
    require(i == len(events) and marking == net.final, "witness ends before goal")
    require(same(item["deviations"], deviations), "incorrect deviation indexes")
    require(same(item["cost"], total), "incorrect witness total")


def proof_states(rows, net, events, cost=None):
    require(isinstance(rows, list), "proof must be a list")
    values = {}
    for row in rows:
        require(isinstance(row, list) and len(row) == (2 if cost is None else 3), "invalid proof row")
        i, m = row[:2]
        require(whole(i) and i <= len(events) and isinstance(m, list) and len(m) == len(net.places)
                and all(whole(x) for x in m), "invalid product state")
        state = i, tuple(m)
        require(state not in values, "duplicate proof row")
        value = None if cost is None else row[2]
        require(cost is None or (whole(value) and value < cost), "invalid potential")
        values[state] = value
    return values


def check_case(net, events, item, limit):
    common = "case trace_sha256 status states_seen states_settled"
    status = item.get("status")
    require(status in ("optimal", "unreachable", "budget"), "unknown status")
    suffix = {"optimal": "cost steps deviations lower_bound", "unreachable": "closed", "budget": ""}
    exact_keys(item, common + " " + suffix[status], "case report")
    require(item["trace_sha256"] == digest([item["case"], events]), "source trace mismatch")
    seen, settled = item["states_seen"], item["states_settled"]
    require(whole(seen, 1) and whole(settled, 1) and settled <= seen <= limit, "invalid state counts")
    if status == "budget":
        require(seen == limit, "budget claim without reaching state limit")
        return
    start, goal = (0, net.initial), (len(events), net.final)
    if status == "unreachable":
        closed = proof_states(item["closed"], net, events)
        require(start in closed and goal not in closed and len(closed) == seen == settled,
                "incorrect closed set endpoints/size")
        for state in closed:
            require(all(nxt in closed for nxt, _ in adjacent(net, events, state)), "open edge in closed set")
        return
    replay(net, events, item)
    cost = item["cost"]
    values = proof_states(item["lower_bound"], net, events, cost)
    require(values.get(start, cost) == 0 and values.get(goal, cost) == cost, "incorrect potential endpoints")
    for state, value in values.items():
        for nxt, w in adjacent(net, events, state):
            require(values.get(nxt, cost) <= value + w, "lower-bound inequality fails")


def verify(net, cases, report):
    exact_keys(report, "format model model_sha256 places costs max_states cases", "report")
    require(report["format"] == "trace-alignment/1" and report["model"] == net.id
            and report["model_sha256"] == net.hash and same(report["costs"], net.costs)
            and same(report["places"], list(net.places)), "model/format mismatch")
    require(whole(report["max_states"], 1), "invalid budget")
    require(isinstance(report["cases"], list), "invalid case reports")
    checked = set()
    for item in report["cases"]:
        require(isinstance(item, dict), "case report must be an object")
        case = item.get("case")
        require(isinstance(case, str) and case in cases and case not in checked, "unknown/duplicate case")
        check_case(net, cases[case], item, report["max_states"])
        checked.add(case)
    require(checked == set(cases), "missing input cases")
