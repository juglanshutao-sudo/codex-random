"""Read a formation score and analyze simultaneous distances using rational arithmetic."""
from bisect import bisect_right
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction as F
from itertools import combinations
import json
from math import sqrt
from pathlib import Path


def fields(obj, required, optional=()):
    if not isinstance(obj, dict):
        raise ValueError("expected a JSON object")
    missing = set(required) - obj.keys()
    unknown = obj.keys() - set(required) - set(optional)
    if missing or unknown:
        raise ValueError(f"missing fields {sorted(missing)}, unknown fields {sorted(unknown)}")
    return obj


def number(value, label, high=1_000_000):
    if isinstance(value, bool) or not isinstance(value, (int, Decimal, F)):
        raise ValueError(f"{label} must be a finite decimal number")
    if isinstance(value, Decimal) and (not value.is_finite() or value.as_tuple().exponent < -9):
        raise ValueError(f"{label} must be finite with at most nine decimal places")
    if not 0 <= value <= high:
        raise ValueError(f"{label} must be between 0 and {high}")
    return F(value)


def label(value, limit):
    if not isinstance(value, str) or not value.strip() or len(value) > limit or not value.isprintable():
        raise ValueError(f"expected 1–{limit} printable characters")
    return value


def unique_keys(pairs):
    values = {}
    for key, value in pairs:
        if key in values:
            raise ValueError(f"duplicate JSON key {key!r}")
        values[key] = value
    return values


def point(raw, stage):
    if not isinstance(raw, list) or len(raw) != 2:
        raise ValueError("position needs [x, y] metres")
    return tuple(number(n, axis, bound) for n, axis, bound in zip(raw, "xy", stage))


@dataclass
class Formation:
    count: F
    name: str
    note: str
    positions: dict
    via: dict


@dataclass
class Score:
    title: str
    stage: tuple
    clearance: F
    cast: list
    pictures: list


def load_score(path):
    doc = json.loads(Path(path).read_text(encoding="utf-8"), parse_float=Decimal,
                     parse_constant=Decimal, object_pairs_hook=unique_keys)
    fields(doc, ["format", "title", "stage_m", "clearance_m", "cast", "pictures"])
    if doc["format"] != "press-trace/1":
        raise ValueError("expected format press-trace/1")
    title = label(doc["title"], 64)
    stage = point(doc["stage_m"], (1000, 1000))
    clearance = number(doc["clearance_m"], "clearance_m", 1000)
    if min(*stage, clearance) == 0:
        raise ValueError("stage dimensions and clearance_m must be positive")
    cast = doc["cast"]
    if not isinstance(cast, list) or not 2 <= len(cast) <= 24:
        raise ValueError("cast needs 2–24 unique names")
    if len({label(name, 24) for name in cast}) != len(cast):
        raise ValueError("duplicate performer")
    sequence = doc["pictures"]
    if not isinstance(sequence, list) or not 2 <= len(sequence) <= 256:
        raise ValueError("expected 2–256 pictures")
    pictures = []
    for idx, raw in enumerate(sequence):
        try:
            fields(raw, ["count", "name", "positions"], ["note", "via"])
            count = number(raw["count"], "count")
            if pictures and pictures[-1].count >= count:
                raise ValueError("counts must increase")
            fields(raw["positions"], cast)
            positions = {name: point(raw["positions"][name], stage) for name in cast}
            via = {}
            for name, steps in fields(raw.get("via", {}), [], cast).items():
                if not isinstance(steps, list) or not 1 <= len(steps) <= 64:
                    raise ValueError("via needs 1–64 timed points per performer")
                route = []
                last = count
                for step in steps:
                    if not isinstance(step, list) or len(step) != 3:
                        raise ValueError("via step needs [count, x, y]")
                    when = number(step[0], "waypoint count")
                    if when <= last:
                        raise ValueError("outgoing waypoint counts must increase after this picture")
                    route.append((when, point(step[1:], stage)))
                    last = when
                via[name] = route
            if pictures and any(r[-1][0] >= count for r in pictures[-1].via.values()):
                raise ValueError("previous picture's waypoints must precede this picture")
            note = label(raw["note"], 160) if "note" in raw else ""
            pictures.append(Formation(count, label(raw["name"], 38), note, positions, via))
        except ValueError as exc:
            raise ValueError(f"picture {idx + 1}: {exc}") from exc
    if pictures[-1].via:
        raise ValueError("last picture cannot have outgoing waypoints")
    return Score(title, stage, clearance, cast, pictures)


def tracks(start, end):
    return {name: [(start.count, xy), *start.via.get(name, []), (end.count, end.positions[name])]
            for name, xy in start.positions.items()}


def blend(a, b, u):
    return tuple(p + (q - p) * u for p, q in zip(a, b))


def position(track, t):
    if not track[0][0] <= t <= track[-1][0]:
        raise ValueError("count outside track")
    index = min(len(track) - 2, bisect_right(track, t, key=lambda s: s[0]) - 1)
    start, a = track[index]
    end, b = track[index + 1]
    return blend(a, b, (t - start) / (end - start))


def nearest(first, second):
    times = sorted({s[0] for track in (first, second) for s in track})
    best = None
    for begin, end in zip(times, times[1:]):
        a, b = position(first, begin), position(second, begin)
        aa, bb = position(first, end), position(second, end)
        rx, ry = a[0] - b[0], a[1] - b[1]
        dx, dy = aa[0] - bb[0] - rx, aa[1] - bb[1] - ry
        speed2 = dx**2 + dy**2
        u = max(0, min(1, -(rx * dx + ry * dy) / speed2)) if speed2 else 0
        distance2 = (rx + u * dx)**2 + (ry + u * dy)**2
        candidate = (distance2, begin + u * (end - begin), blend(a, aa, u), blend(b, bb, u))
        if best is None or candidate[:2] < best[:2]:
            best = candidate
    return best


def analyze(score):
    transitions = []
    for start, end in zip(score.pictures, score.pictures[1:]):
        routes = tracks(start, end)
        pairs = []
        for a, b in combinations(score.cast, 2):
            squared, count, p, q = nearest(routes[a], routes[b])
            pairs.append({"pair": [a, b], "count": float(count), "exact_count": str(count),
                          "distance_m": sqrt(squared), "exact_squared_m": str(squared),
                          "positions_m": [list(map(float, xy)) for xy in (p, q)],
                          "below": squared < score.clearance**2})
        pairs.sort(key=lambda w: (F(w["exact_squared_m"]), F(w["exact_count"])))
        transitions.append({"from": start.name, "to": end.name, "counts": [float(start.count), float(end.count)],
                            "below_pairs": sum(w["below"] for w in pairs), "pairs": pairs})
    return {"format": "press-trace-report/1", "title": score.title, "clearance_m": float(score.clearance),
            "transitions": transitions}
