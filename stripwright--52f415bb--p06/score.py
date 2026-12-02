"""Project schema and exact same-lane arrangement on an integer timing grid."""
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from math import ceil
import json
import re

PITCHES = tuple(f"{p}{octave}" for octave in (4, 5) for p in "CDEFGAB") + ("C6",)
DEFAULT_MACHINE = dict(width_mm=41, row_pitch_mm=2, low_edge_mm=6.5, hole_mm=2,
                       gap_mm=6, tick_mm=2, reverse=False)
DEFAULT_TIME = dict(bpm=96, ticks_per_beat=4)


class ScoreError(ValueError):
    pass


def integer(value, name, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ScoreError(f"{name} must be an integer in [{low}, {high}]")
    return value


def microns(value, name):
    try:
        um = Decimal(str(value)) * 1000
        if um.is_finite() and 100 <= um <= 250000 and um == um.to_integral_value():
            return int(um)
    except (ValueError, InvalidOperation):
        pass
    raise ScoreError(f"{name} must be 0.1..250 mm, with at most 3 decimals")


def fresh(title):
    return dict(format=1, title=title, timing=DEFAULT_TIME.copy(), machine=DEFAULT_MACHINE.copy(), notes=[])


def validate(project):
    if not isinstance(project, dict) or type(project.get("format")) is not int or project["format"] != 1:
        raise ScoreError("expected a Stripwright format 1 project")
    if not isinstance(project.get("title"), str) or not project["title"].strip():
        raise ScoreError("project title is missing")
    timing = project.get("timing")
    machine = project.get("machine")
    if not isinstance(timing, dict) or not isinstance(machine, dict):
        raise ScoreError("timing and machine objects are required")
    bpm = integer(timing.get("bpm"), "bpm", 20, 360)
    division = integer(timing.get("ticks_per_beat"), "ticks_per_beat", 1, 96)
    geom = {k: microns(machine.get(k), k) for k in DEFAULT_MACHINE if k.endswith("_mm")}
    if type(machine.get("reverse")) is not bool:
        raise ScoreError("machine.reverse must be true or false")
    if (geom["row_pitch_mm"] < geom["hole_mm"] or 2*geom["low_edge_mm"] < geom["hole_mm"] or
        2*(geom["width_mm"] - geom["low_edge_mm"] - 14*geom["row_pitch_mm"]) < geom["hole_mm"]):
        raise ScoreError("15 full punch holes must fit across the strip without overlapping")
    if geom["width_mm"] > 75000 or geom["hole_mm"] > 6000:
        raise ScoreError("supported strip width <= 75 mm and hole diameter <= 6 mm")
    if geom["gap_mm"] < geom["hole_mm"]:
        raise ScoreError("gap_mm must be at least the hole diameter")
    if not isinstance(project.get("notes"), list) or len(project["notes"]) > 10000:
        raise ScoreError("notes must be a list with at most 10000 events")
    ids = set()
    for n in project["notes"]:
        if not isinstance(n, dict):
            raise ScoreError("invalid note record")
        label = n.get("id")
        if not isinstance(label, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", label) or label in ids:
            raise ScoreError(f"invalid or duplicate note id {label!r}")
        ids.add(label)
        tick = integer(n.get("tick"), f"{label}.tick", 0, 1000000)
        window = integer(n.get("window", 0), f"{label}.window", 0, 96)
        if (tick + window)*60 > 900*bpm*division:
            raise ScoreError(f"{label}: preview exceeds 15 minutes")
        if (tick + window)*geom["tick_mm"] > 30000000:
            raise ScoreError(f"{label}: strip exceeds 30 m")
        p = n.get("pitch")
        if not isinstance(p, str) or not re.fullmatch(r"[A-G](?:#|b)?[0-8]", p):
            raise ScoreError(f"{label}: invalid pitch")
        if any(type(n.get(k, False)) is not bool for k in ("locked","omit")):
            raise ScoreError(f"{label}: locked and omit must be booleans")
        if n.get("locked") and n.get("omit"):
            raise ScoreError(f"{label}: cannot omit a locked note")
    return geom


def load(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    validate(data)
    return data


@dataclass(slots=True)
class Step:
    prev: object
    id: str
    tick: int


def optimize_lane(notes, gap, cap):
    """Score is (-retained, sum of squared displacements). Lower wins."""
    notes = sorted(notes, key=lambda n: n["tick"])
    locks = [n for n in notes if n.get("locked")]
    for left, right in zip(locks, locks[1:]):
        if right["tick"] - left["tick"] < gap:
            raise ScoreError(f"locked {left['id']} and {right['id']} on {left['pitch']}: "
                             f"{right['tick']-left['tick']} ticks apart, need {gap}")
    # Dropping an optional event keeps its state. Taking it appends a backpointer.
    frontier = [(-gap, (0, 0), None)]
    for n in notes:
        target = n["tick"]
        radius = 0 if n.get("locked") else min(cap, n.get("window", 0))
        merged = {} if n.get("locked") else {t:(v,node) for t,v,node in frontier}
        eligible = 0
        best = None
        for x in range(max(target-radius, 0), target+radius+1):
            while eligible < len(frontier) and frontier[eligible][0] <= x-gap:
                _, val, link = frontier[eligible]
                if best is None or val < best[0]:
                    best = val, link
                eligible += 1
            if best is None:
                continue
            val, link = best
            score = val[0]-1, val[1] + (x-target)**2
            if x not in merged or score < merged[x][0]:
                merged[x] = score, Step(link, n["id"], x)
        # An earlier last hit with equal/better cost dominates a later one.
        frontier = []
        for t in sorted(merged):
            v, node = merged[t]
            if not frontier or v < frontier[-1][1]:
                frontier.append((t, v, node))
    _, _, node = frontier[-1]
    chosen = {}
    while node:
        chosen[node.id] = node.tick
        node = node.prev
    return chosen


def arrange(project, cap=96):
    geo = validate(project)
    integer(cap, "cap", 0, 96)
    min_ticks = (geo["gap_mm"] + geo["tick_mm"] - 1) // geo["tick_mm"]
    lanes = {p:[] for p in PITCHES}
    for n in project["notes"]:
        if n.get("omit"):
            continue
        if n["pitch"] not in lanes:
            raise ScoreError(f"{n['id']}: {n['pitch']} unavailable; edit its pitch or explicitly omit it")
        lanes[n["pitch"]].append(n)
    chosen = {}
    for seq in lanes.values():
        chosen.update(optimize_lane(seq, min_ticks, cap))
    rows = []
    for n in project["notes"]:
        t = chosen.get(n["id"])
        d = None if t is None else t-n["tick"]
        reason = "user-omitted" if n.get("omit") else "spacing-omitted" if t is None else "shifted" if d else "unchanged"
        rows.append(dict(id=n["id"], pitch=n["pitch"], source_tick=n["tick"], final_tick=t,
                         delta_tick=d, locked=n.get("locked",False), result=reason))
    return rows
