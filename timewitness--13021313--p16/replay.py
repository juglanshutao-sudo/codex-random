"""Verify the entire JSON answer independently, without calling the solver."""
from formats import keys, require


def limits(data, reverse):
    # Bellman-Ford dynamic programming. On iteration k, paths use at most k arcs.
    origin = data["origin"]
    best = {origin: 0}
    for _ in range(len(data["events"]) - 1):
        new = dict(best)
        for row in data["constraints"]:
            a, b = row["from"], row["to"]
            if reverse:
                a, b = b, a
            for u, v, step in ((a, b, row["max"]),
                               (b, a, None if row["min"] is None else -row["min"])):
                if step is not None and u in best:
                    candidate = best[u] + step
                    if v not in new or candidate < new[v]:
                        new[v] = candidate
        if new == best:
            break
        best = new
    return best


def verify_schedule(data, times):
    events = data["events"]
    keys(times, events, "schedule")
    require(all(type(times[v]) is int for v in events), "non-integer time")
    require(times[data["origin"]] == 0, "origin time must be zero")
    for row in data["constraints"]:
        delta = times[row["to"]] - times[row["from"]]
        require((row["min"] is None or delta >= row["min"]) and
                (row["max"] is None or delta <= row["max"]), f"schedule violates {row['id']}")


def verify_feasible(data, report):
    keys(report, ("status", "origin", "schedule", "windows"), "feasible report")
    require(report["origin"] == data["origin"], "origin differs")
    events = data["events"]
    verify_schedule(data, report["schedule"])
    keys(report["windows"], events, "windows")
    hi, back = limits(data, False), limits(data, True)
    for v, actual in report["windows"].items():
        keys(actual, ("min", "max"), f"{v} window")
        for side, expected in (("min", -back[v] if v in back else None), ("max", hi.get(v))):
            require(type(actual[side]) is type(expected) and actual[side] == expected,
                    f"{v}: incorrect {side} window")


def replay_edges(data, steps, start):
    rows = {r["id"]: r for r in data["constraints"]}
    total = 0
    last = start
    for edge in steps:
        keys(edge, ("label", "side", "start", "end", "weight"), "edge")
        label, side = edge["label"], edge["side"]
        require(isinstance(label, str) and label in rows, "unknown edge label")
        require(side in ("min", "max"), "unknown edge side")
        row = rows[label]
        require(row[side] is not None, f"{label}: missing {side} bound")
        if side == "min":
            a, b, w = row["to"], row["from"], -row[side]
        else:
            a, b, w = row["from"], row["to"], row[side]
        require(edge["start"] == a and edge["end"] == b and
                type(edge["weight"]) is int and edge["weight"] == w, f"{label}: edge mismatch")
        require(last == a, "disconnected or misdirected steps")
        last = b
        total += w
    return last, total


def verify_cycle(data, report):
    keys(report, ("status", "cycle", "sum"), "conflict report")
    steps = report["cycle"]
    require(isinstance(steps, list) and steps and isinstance(steps[0], dict),
            "cycle must contain an edge")
    first = steps[0].get("start")
    last, total = replay_edges(data, steps, first)
    require(last == first, "cycle is open")
    require(type(report["sum"]) is int and report["sum"] == total < 0, "incorrect negative sum")


def verify_bound(data, report):
    common = ("status", "origin", "event", "side", "schedule", "value")
    open_end = report.get("value") is None
    keys(report, common + (("cut",) if open_end else ("path", "sum")), "bound report")
    origin, target, side = report["origin"], report["event"], report["side"]
    require(origin == data["origin"] and target in data["events"], "unknown event or origin")
    require(side in ("min", "max"), "unknown bound side")
    verify_schedule(data, report["schedule"])
    reverse = side == "min"
    if open_end:
        nodes = report["cut"]
        require(isinstance(nodes, list) and all(isinstance(v, str) for v in nodes),
                "cut must be a list of events")
        cut = set(nodes)
        require(len(cut) == len(nodes) and cut <= set(data["events"]), "invalid cut event")
        require(origin in cut and target not in cut, "cut must separate origin from event")
        for row in data["constraints"]:
            a, b = row["from"], row["to"]
            if reverse:
                a, b = b, a
            require(row["max"] is None or a not in cut or b in cut, f"{row['id']}: cut leaks")
            require(row["min"] is None or b not in cut or a in cut, f"{row['id']}: cut leaks")
        return
    start, finish = (target, origin) if reverse else (origin, target)
    require(isinstance(report["path"], list), "path must be a list")
    end, total = replay_edges(data, report["path"], start)
    value = report["value"]
    require(end == finish, "wrong path endpoint")
    require(type(report["sum"]) is int and total == report["sum"], "incorrect path sum")
    require(type(value) is int and value == (-total if reverse else total), "incorrect bound")
    require(report["schedule"][target] == value, "schedule does not attain the bound")


def verify(data, report):
    require(isinstance(report, dict), "report must be an object")
    if report.get("status") == "feasible":
        verify_feasible(data, report)
    elif report.get("status") == "bound":
        verify_bound(data, report)
    elif report.get("status") == "infeasible":
        verify_cycle(data, report)
    else:
        require(False, "unknown report status")
