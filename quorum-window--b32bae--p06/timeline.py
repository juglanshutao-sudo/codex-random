"""Continuous UTC interval algebra, using integer epoch seconds."""
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone


def stamp(value):
    return datetime.fromtimestamp(value, timezone.utc).isoformat().replace("+00:00", "Z")


@dataclass(frozen=True)
class Fact:
    person: str
    kind: str
    ref: str
    start: int
    end: int


def timeline(start, end, people, facts):
    events = defaultdict(list)
    events[start]
    events[end]
    for fact in facts:
        left, right = max(start, fact.start), min(end, fact.end)
        if left < right:
            events[left].append((True, fact))
            events[right].append((False, fact))
    active = {p: defaultdict(set) for p in people}
    rows = []
    points = sorted(events)
    for left, right in zip(points, points[1:]):
        for starts, f in events[left]:
            refs = active[f.person][f.kind]
            (refs.add if starts else refs.discard)(f.ref)
        states = {}
        for p, kinds in active.items():
            state = next((s for s in ("busy", "tentative", "free", "covered") if kinds[s]), "unknown")
            states[p] = {"state": state, "evidence": {s: sorted(v) for s, v in kinds.items() if v}}
        rows.append({"start": stamp(left), "end": stamp(right), "seconds": right-left, "people": states})
    return rows


def blocked(person, policy):
    return person["state"] in ({"busy", "unknown", "tentative"} if policy == "strict" else {"busy", "unknown"})


def epoch(utc):
    return int(datetime.fromisoformat(utc).timestamp())


def evaluate(rows, duration, policy):
    windows = []
    cuts = []
    for row in rows:
        blockers = [p for p, v in row["people"].items() if blocked(v, policy)]
        if blockers:
            cuts.append({k: row[k] for k in ("start", "end", "seconds")} | {"blockers": blockers})
        elif windows and windows[-1]["end"] == row["start"]:
            windows[-1]["end"] = row["end"]
        else:
            windows.append({"start": row["start"], "end": row["end"]})
    for w in windows:
        a, b = epoch(w["start"]), epoch(w["end"])
        w["seconds"] = b-a
        w["start_range_inclusive"] = [w["start"], stamp(b-duration)] if b-a >= duration else None
    return {"policy": policy, "windows": windows, "excluded": cuts,
            "blocked_seconds": sum(c["seconds"] for c in cuts),
            "short_free_seconds": sum(w["seconds"] for w in windows if w["start_range_inclusive"] is None)}
