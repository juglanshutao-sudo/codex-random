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


def verify_feasible(data, report):
    keys(report, ("status", "origin", "schedule", "windows"), "feasible report")
    require(report["origin"] == data["origin"], "origin differs")
    events = data["events"]
    times = report["schedule"]
    keys(times, events, "schedule")
    require(all(type(times[v]) is int for v in events), "non-integer time")
    require(times[data["origin"]] == 0, "origin time must be zero")
    for row in data["constraints"]:
        delta = times[row["to"]] - times[row["from"]]
        require((row["min"] is None or delta >= row["min"]) and
                (row["max"] is None or delta <= row["max"]), f"schedule violates {row['id']}")
    keys(report["windows"], events, "windows")
    hi, back = limits(data, False), limits(data, True)
    for v, actual in report["windows"].items():
        keys(actual, ("min", "max"), f"{v} window")
        for side, expected in (("min", -back[v] if v in back else None), ("max", hi.get(v))):
            require(type(actual[side]) is type(expected) and actual[side] == expected,
                    f"{v}: incorrect {side} window")


def verify_cycle(data, report):
    keys(report, ("status", "cycle", "sum"), "conflict report")
    rows = {r["id"]: r for r in data["constraints"]}
    steps = report["cycle"]
    require(isinstance(steps, list) and steps, "cycle must contain an edge")
    total = 0
    last = None
    for edge in steps:
        keys(edge, ("label", "side", "start", "end", "weight"), "edge")
        label, side = edge["label"], edge["side"]
        require(isinstance(label, str) and label in rows, "unknown cycle label")
        require(side in ("min", "max"), "unknown cycle side")
        row = rows[label]
        require(row[side] is not None, f"{label}: missing {side} bound")
        if side == "min":
            a, b, w = row["to"], row["from"], -row[side]
        else:
            a, b, w = row["from"], row["to"], row[side]
        require(edge["start"] == a and edge["end"] == b and
                type(edge["weight"]) is int and edge["weight"] == w, f"{label}: edge mismatch")
        require(last is None or last == a, "disconnected cycle steps")
        last = b
        total += w
    require(last == steps[0]["start"], "cycle is open")
    require(type(report["sum"]) is int and report["sum"] == total < 0, "incorrect negative sum")


def verify(data, report):
    require(isinstance(report, dict), "report must be an object")
    if report.get("status") == "feasible":
        verify_feasible(data, report)
    elif report.get("status") == "infeasible":
        verify_cycle(data, report)
    else:
        require(False, "unknown report status")
