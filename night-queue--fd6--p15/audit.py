"""Independent certificate replay and exhaustive oracle for small nights."""
import itertools
import json
import math
from model import InputError, charge


def require(ok, message):
    if not ok:
        raise InputError(message)


def same(left, right):
    # JSON booleans are distinct from integer seconds and resource counts.
    return json.dumps(left, sort_keys=True) == json.dumps(right, sort_keys=True)


def verify(night, plan):
    require(type(plan) is dict and plan.get("format") == "night-queue/1", "unknown plan format")
    require(plan.get("manifest_sha256") == night.digest, "manifest checksum mismatch")
    ts = {t.id: t for t in night.targets}
    route = plan.get("route")
    require(type(route) is list and all(type(i) is str and i in ts for i in route),
            "invalid route target")
    require(len(route) == len(set(route)), "repeated target")
    timeline = plan.get("timeline")
    require(type(timeline) is list, "timeline must be an array")
    cursor = 0
    def take(kind):
        nonlocal cursor
        require(cursor < len(timeline), f"missing {kind} segment")
        seg = timeline[cursor]
        cursor += 1
        require(type(seg) is dict and seg.get("kind") == kind, f"expected {kind} at {cursor-1}")
        require(type(seg.get("start_s")) is int and type(seg.get("end_s")) is int and
                seg["start_s"] == now and now < seg["end_s"] <= night.seconds,
                f"invalid time at segment {cursor-1}")
        return seg

    previous, pointing, now, spent, priority = None, night.start, 0, 0, 0
    for name in route:
        t = ts[name]
        leg = charge(pointing, t.pointing)
        if leg:
            seg = take("slew")
            require("from_id" in seg and seg["from_id"] == previous and seg.get("to_id") == name,
                    "slew endpoints mismatch")
            require(same(seg.get("arcsec"), leg), "slew charge mismatch")
            seconds = math.ceil(leg / night.rate)
            require(seg["end_s"] - now == seconds, "slew duration mismatch")
            now += seconds
        arrival = now
        if cursor < len(timeline) and isinstance(timeline[cursor], dict) and timeline[cursor].get("kind") == "wait":
            seg = take("wait")
            require(seg.get("for_id") == name, "wait target mismatch")
            now = seg["end_s"]
        seg = take("expose")
        require(seg.get("target") == name, "exposure order mismatch")
        end, idx = seg["end_s"], seg.get("window_index")
        require(type(idx) is int and 0 <= idx < len(t.windows), "invalid window index")
        lo, hi = t.windows[idx]
        require(lo <= now and end <= hi and end-now == t.exposure, "exposure duration/window mismatch")
        choices = [(max(arrival, start), index) for index,(start, stop) in enumerate(t.windows)
                   if max(arrival, start) + t.exposure <= stop]
        require((now,idx) == min(choices), "noncanonical exposure start or window index")
        now, spent, priority = end, spent + leg, priority + t.priority
        previous, pointing = name, t.pointing
    require(spent <= night.budget, "slew budget exceeded")
    for key, value in (("priority", priority), ("finish_s", now), ("slew_arcsec", spent)):
        require(same(plan.get(key), value), f"{key} mismatch")
    if now < night.seconds:
        require(take("idle")["end_s"] == night.seconds, "idle must close the night")
    require(cursor == len(timeline), "unexpected trailing segment")


def enumerate_night(night):
    """Enumerate *every* ordered subset, testing direct time and resource constraints."""
    ts = {t.id:t for t in night.targets}
    require(len(ts) <= 8, "permutation audit supports at most 8 targets")
    coords = {None: night.start, **{k:t.pointing for k,t in ts.items()}}
    legs = {(a,b): charge(p, ts[b].pointing) for a,p in coords.items() for b in ts}
    optimum = (0, 0, 0, ())
    forced = {name: None for name in ts}
    tested = accepted = 1
    for length in range(1, len(ts)+1):
        for route in itertools.permutations(ts, length):
            tested += 1
            prev, end, total, prize = None, 0, 0, 0
            for name in route:
                t = ts[name]
                leg = legs[prev, name]
                total += leg
                arrival = end + math.ceil(leg / night.rate)
                finishes = [max(arrival, lo) + t.exposure for lo, hi in t.windows
                            if max(arrival, lo) + t.exposure <= hi]
                if total > night.budget or not finishes:
                    break
                end, prize, prev = min(finishes), prize + t.priority, name
            else:
                accepted += 1
                candidate = (-prize, end, total, route)
                optimum = min(optimum, candidate)
                for name in route:
                    if forced[name] is None or candidate < forced[name]:
                        forced[name] = candidate
    return optimum, forced, tested, accepted


def check_optimum(night, plan):
    best, forced, tested, accepted = enumerate_night(night)
    require(same([plan["priority"], plan["finish_s"], plan["slew_arcsec"], plan["route"]],
                 [-best[0], best[1], best[2], list(best[3])]), "suboptimal route")
    rows = plan.get("omissions")
    require(type(rows) is list and all(type(row) is dict for row in rows), "invalid omissions")
    missed = [t for t in night.targets if t.id not in plan["route"]]
    require([r.get("target") for r in rows] == [t.id for t in missed], "omitted target list mismatch")
    for row, t in zip(rows, missed):
        alt = forced[t.id]
        leg = charge(night.start, t.pointing)
        arrival = math.ceil(leg / night.rate)
        candidates = [(max(lo, arrival), idx) for idx,(lo,hi) in enumerate(t.windows)
                      if max(lo, arrival) + t.exposure <= hi]
        expected = dict(target=t.id, direct_arcsec=leg, direct_arrival_s=arrival,
                        direct_within_budget=leg <= night.budget,
                        direct_window_index=min(candidates)[1] if candidates else None)
        if alt is None:
            expected["reason"] = "no feasible route contains target"
        else:
            expected.update(reason="best containing route loses objective tie-break" if alt[0] == best[0]
                            else "including target reduces best priority", priority_cost=alt[0]-best[0],
                            best_with_priority=-alt[0], best_with_finish_s=alt[1],
                            best_with_slew_arcsec=alt[2], best_with_route=list(alt[3]))
        require(same(row, expected), f"omission diagnosis mismatch for {t.id}")
    return tested, accepted
