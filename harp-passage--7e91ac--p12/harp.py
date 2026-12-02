"""Compile a concert-harp rehearsal plan using exact finite-state search."""
import argparse
from dataclasses import dataclass, replace
from functools import cache
from itertools import product
import json
from pathlib import Path
import re
import sys

ORDER = "DCBEFGA"
BASE = (2, 0, 11, 4, 5, 7, 9)
ACC = {-1: "b", 0: "", 1: "#"}
VALUE = {"b": -1, "n": 0, "#": 1}
STATES = tuple(product((-1, 0, 1), repeat=7))
LEFT = tuple(product((-1, 0, 1), repeat=3))
RIGHT = tuple(product((-1, 0, 1), repeat=4))
NATURAL = STATES.index((0,) * 7)
# Each option is (pedal index, position, playable string spelling).
STRINGS = {}
for octv in range(1, 8):
    for i, (letter, pitch) in enumerate(zip(ORDER, BASE)):
        natural = 12 * (octv + 1) + pitch
        if 28 <= natural <= 101:  # String E1 through F7 inclusive
            for pos, acc in ACC.items():
                STRINGS.setdefault(natural + pos, []).append((i, pos, f"{letter}{acc}{octv}"))


class InputError(ValueError):
    pass


def fields(record, allowed, where):
    if not isinstance(record, dict) or set(record) - set(allowed):
        raise InputError(f"{where}: expected an object with fields {', '.join(allowed)}")


def label(value, where):
    if not isinstance(value, str) or not value.strip() or not value.isprintable():
        raise InputError(f"{where}: expected nonempty single-line text")
    return value


def positions(value, where):
    fields(value, ORDER, where)
    if any(not isinstance(pos, str) or pos not in VALUE for pos in value.values()):
        raise InputError(f"{where}: positions must be b, n or #")
    return {ORDER.index(key): VALUE[pos] for key, pos in value.items()}


def note(token):
    if not isinstance(token, str):
        raise InputError("notes must be strings such as Db4")
    m = re.fullmatch(r"([A-G])([b#♭♯♮]?)([0-9])", token)
    if not m:
        raise InputError(f"invalid note {token!r}, expected e.g. C#4")
    letter, acc, octave = m.groups()
    acc = {"♭": "b", "♯": "#", "♮": ""}.get(acc, acc)
    token = f"{letter}{acc}{octave}"
    pitch = 12 * (int(octave) + 1) + BASE[ORDER.index(letter)] + VALUE[acc or "n"]
    if pitch not in STRINGS:
        raise InputError(f"{token}: outside the modeled pedal-controlled strings E1–F7")
    return token, pitch


@dataclass(frozen=True)
class Ring:
    string: str
    pitch: int
    pedal: int
    position: int
    start: int
    through: int

    def describe(self):
        return f"{self.string} (events {self.start}–{self.through})"


@dataclass(frozen=True)
class Event:
    cue: str
    notes: tuple
    pins: dict
    slots: int
    index: int
    rings: tuple


def read_rings(value, index, last, notes, cue):
    if not isinstance(value, list):
        raise InputError(f"{cue}: let_ring must be a list of physical strings and end events")
    rings = []
    used = set()
    for item in value:
        fields(item, ("string", "through"), cue + " let_ring")
        string, pitch = note(item.get("string"))
        through = item.get("through")
        if type(through) is not int or not index < through <= last:
            raise InputError(f"{cue}: through must be a later event number up to {last}")
        if pitch not in {p for _, p in notes} or pitch in used:
            raise InputError(f"{cue}: {string} must correspond to a distinct attacked pitch here")
        physical = next((opt for opt in STRINGS[pitch] if opt[2] == string), None)
        if physical is None:
            raise InputError(f"{cue}: {string} is outside the modeled physical strings")
        pedal, position, _ = physical
        rings.append(Ring(string, pitch, pedal, position, index, through))
        used.add(pitch)
    return rings


def read_score(data):
    fields(data, ("title", "initial", "events"), "score")
    title = label(data.get("title"), "title")
    initial = [0] * 7
    for i, pos in positions(data.get("initial", {}), "initial").items():
        initial[i] = pos
    raw = data.get("events")
    if not isinstance(raw, list) or not raw:
        raise InputError("events: expected a nonempty list")
    events = []
    ringing = []
    for ix, item in enumerate(raw, 1):
        where = f"event {ix}"
        fields(item, ("cue", "notes", "pins", "slots", "let_ring"), where)
        cue = label(item.get("cue"), where + " cue")
        tokens = item.get("notes")
        if not isinstance(tokens, list):
            raise InputError(f"{cue}: notes must be a list (use [] for a rest)")
        notes = tuple(map(note, tokens))
        if len(set(p for _, p in notes)) != len(notes):
            raise InputError(f"{cue}: duplicate sounding pitch in chord")
        slots = item.get("slots", 8)
        if type(slots) is not int or not 0 <= slots <= 8:
            raise InputError(f"{cue}: slots must be an integer from 0 to 8")
        ringing = [ring for ring in ringing if ring.through >= ix]
        ringing.extend(read_rings(item.get("let_ring", []), ix, len(raw), notes, cue))
        events.append(Event(cue, notes, positions(item.get("pins", {}), cue + " pins"),
                            slots, ix, tuple(ringing)))
    return title, STATES.index(tuple(initial)), events


def string_options(event):
    # A continuing string cannot be plucked again until its requested decay ends.
    occupied = {ring.string for ring in event.rings if ring.start < event.index}
    attacks = {ring.pitch: ring.string for ring in event.rings if ring.start == event.index}
    return [(token, [option for option in STRINGS[pitch]
                     if option[2] not in occupied and (pitch not in attacks or option[2] == attacks[pitch])])
            for token, pitch in event.notes]


def choose_strings(state, options):
    names = []
    penalty = 0
    for written, strings in options:
        choices = [name for i, pos, name in strings if state[i] == pos]
        if not choices:
            return None
        name = written if written in choices else min(choices)
        names.append(name)
        penalty += name != written
    return penalty, names


def candidates(event, *, first_only=False):
    out = {}
    constraints = list(event.pins.items()) + [(r.pedal, r.position) for r in event.rings]
    options = string_options(event)
    for ix, state in enumerate(STATES):
        if any(state[i] != p for i, p in constraints):
            continue
        choice = choose_strings(state, options)
        if choice is not None:
            out[ix] = choice
            if first_only:
                break
    return out


def setting_text(state):
    pieces = [letter + (ACC[pos] or "n") for letter, pos in zip(ORDER, state)]
    return " ".join(pieces[:3]) + " | " + " ".join(pieces[3:])


def diagram(state):
    marks = "".join("^-v"[n + 1] for n in state)
    return marks[:3] + "|" + marks[3:]


def foot_steps(old, new):
    diff = [abs(a - b) for a, b in zip(old, new)]
    return sum(diff[:3]), sum(diff[3:])


@cache
def neighbors(side, slots):
    sides = LEFT if side == "L" else RIGHT
    return tuple(tuple((j, dist) for j, other in enumerate(sides)
                       if (dist := sum(abs(a - b) for a, b in zip(state, other))) <= slots)
                 for state in sides)


def advance(previous, targets, slots):
    """Separate left and right min-plus updates; keep original parent for backtracking."""
    middle = {}
    for source, (notches, respells) in previous.items():
        left, right = divmod(source, len(RIGHT))
        for new_left, distance in neighbors("L", slots)[left]:
            key = (new_left, right)
            value = (notches + distance, respells, source)
            if key not in middle or value < middle[key]:
                middle[key] = value
    costs, back = {}, {}
    for target, (penalty, _) in targets.items():
        left, right = divmod(target, len(RIGHT))
        best = None
        for old_right, distance in neighbors("R", slots)[right]:
            via = middle.get((left, old_right))
            if via is not None:
                value = via[0] + distance, via[1] + penalty, via[2]
                if best is None or value < best:
                    best = value
        if best is not None:
            costs[target], back[target] = best[:2], best[2]
    return costs, back


def moves(old, new):
    return [ORDER[i] + (ACC[b] or "n") for i, (a, b) in enumerate(zip(old, new)) if a != b]


def conflict_core(event):
    # Removing a ringing condition can also free a string for a new attack.
    conditions = ([("note", n, n[0]) for n in event.notes] +
                  [("pin", (i, p), f"pin {ORDER[i]}{ACC[p] or 'n'}") for i, p in event.pins.items()] +
                  [("ring", r, "ring " + r.describe()) for r in event.rings])
    core = conditions.copy()
    for condition in conditions:
        others = [c for c in core if c is not condition]
        trial = replace(event, notes=tuple(v for t, v, _ in others if t == "note"),
                        pins=dict(v for t, v, _ in others if t == "pin"),
                        rings=tuple(v for t, v, _ in others if t == "ring"))
        if not candidates(trial, first_only=True):
            core = others
    return [name for _, _, name in core]


def ring_info(event):
    if not event.rings:
        return {}
    return {"ringing": [{"string": r.string, "from": r.start, "through": r.through}
                        for r in event.rings]}


def compile_plan(data):
    title, initial, events = read_score(data)
    costs = {initial: (0, 0)}
    parents = []
    for ix, event in enumerate(events, 1):
        targets = candidates(event)
        failure = {"status": "infeasible", "title": title, "index": ix, "cue": event.cue, **ring_info(event)}
        if not targets:
            return {**failure, "reason": "chord", "configurations_examined": len(STATES),
                    "conflicting_conditions": conflict_core(event)}
        new_costs, back = advance(costs, targets, event.slots)
        if not new_costs:
            for cap in range(event.slots + 1, 9):
                relaxed, links = advance(costs, targets, cap)
                if relaxed:
                    end = min(relaxed, key=lambda k: (relaxed[k], k))
                    start = links[end]
                    return {**failure, "reason": "window", "slots": event.slots,
                            "reachable_before": len(costs), "compatible_here": len(targets),
                            "minimum_slots_here": cap, "from": setting_text(STATES[start]),
                            "to": setting_text(STATES[end]),
                            "foot_steps": list(foot_steps(STATES[start], STATES[end]))}
        costs = new_costs
        parents.append(back)
    best = min(costs, key=lambda k: (costs[k], k))
    total, replacements = costs[best]
    path = [best]
    for edges in reversed(parents):
        path.append(edges[path[-1]])
    path.reverse()
    rows = []
    for event, old_id, new_id in zip(events, path, path[1:]):
        old, state = STATES[old_id], STATES[new_id]
        _, played = choose_strings(state, string_options(event))
        rows.append({"cue": event.cue, "written": [s for s, _ in event.notes],
                     "play": played, "setting": setting_text(state),
                     "diagram": diagram(state), "moves": moves(old, state),
                     "foot_steps": list(foot_steps(old, state)), "slots": event.slots, **ring_info(event)})
    return {"status": "ok", "title": title, "initial": setting_text(STATES[initial]),
            "notches": total, "respellings": replacements, "events": rows}


def ring_text(row):
    return ", ".join(f"{r['string']} [events {r['from']}–{r['through']}]"
                     for r in row.get("ringing", []))


def chart(result):
    if result["status"] != "ok":
        title = f"UNPLAYABLE   {result['title']} / {result['cue']} (event {result['index']})"
        if result.get("ringing"):
            title += "\nLet ring: " + ring_text(result)
        if result["reason"] == "chord":
            return title + "\nNo pedal setting satisfies: " + ", ".join(result["conflicting_conditions"])
        left, right = result["foot_steps"]
        return (title + f"\nMinimum incoming window: {result['minimum_slots_here']} slots"
                f" (left {left}, right {right}). Allowed: {result['slots']}.\n{result['from']}  →  {result['to']}"
                f"\nPrefix states {result['reachable_before']} · chord settings {result['compatible_here']}")
    lines = [result["title"], f"Initial  {result['initial']}", "Key      ^ flat   - natural   v sharp   | feet",
             f"Total    {result['notches']} notches · {result['respellings']} " +
             ("respelling" if result["respellings"] == 1 else "respellings")]
    for ix, row in enumerate(result["events"], 1):
        notes = " ".join(row["play"]) or "(rest)"
        changes = [f"{a}→{b}" for a, b in zip(row["written"], row["play"]) if a != b]
        lines.extend(["", f"{ix:02}  {row['cue']}   {notes}", f"    {row['diagram']}   {row['setting']}",
                      f"    Before attack: {', '.join(row['moves']) or 'hold'}"
                      f"   L/R {row['foot_steps'][0]}/{row['foot_steps'][1]} of {row['slots']} slots each"])
        if row.get("ringing"):
            lines.append("    Let ring: " + ring_text(row))
        if changes:
            lines.append("    Respell: " + ", ".join(changes))
    return "\n".join(lines)


def unique_keys(pairs):
    record = {}
    for key, value in pairs:
        if key in record:
            raise InputError(f"duplicate JSON key: {key}")
        record[key] = value
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("score", type=Path, help="UTF-8 JSON passage")
    parser.add_argument("--format", choices=("chart", "json"), default="chart")
    args = parser.parse_args()
    try:
        data = json.loads(args.score.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
        result = compile_plan(data)
    except (ValueError, OSError) as exc:
        print(f"harp: {exc}", file=sys.stderr)
        return 2
    print(chart(result) if args.format == "chart" else json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
