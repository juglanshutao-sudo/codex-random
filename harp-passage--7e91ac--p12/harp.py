"""Compile a concert-harp rehearsal plan using exact finite-state search."""
import argparse
from dataclasses import dataclass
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
    token = token.replace("♭", "b").replace("♯", "#").replace("♮", "")
    m = re.fullmatch(r"([A-G])([b#]?)([0-9])", token)
    if not m:
        raise InputError(f"invalid note {token!r}, expected e.g. C#4")
    letter, acc, octave = m.groups()
    pitch = 12 * (int(octave) + 1) + BASE[ORDER.index(letter)] + VALUE[acc or "n"]
    if pitch not in STRINGS:
        raise InputError(f"{token}: outside the modeled pedal-controlled strings E1–F7")
    return token, pitch


@dataclass(frozen=True)
class Event:
    cue: str
    notes: tuple
    pins: dict
    slots: int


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
    for ix, item in enumerate(raw, 1):
        where = f"event {ix}"
        fields(item, ("cue", "notes", "pins", "slots"), where)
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
        events.append(Event(cue, notes, positions(item.get("pins", {}), cue + " pins"), slots))
    return title, STATES.index(tuple(initial)), events


def spellings(state, notes):
    result = []
    for token, pitch in notes:
        choices = [name for i, pos, name in STRINGS[pitch] if state[i] == pos]
        if not choices:
            return None
        result.append(token if token in choices else min(choices))
    return result


def compatible(state, pins):
    return all(state[i] == p for i, p in pins.items())


def candidates(event):
    out = {}
    for ix, s in enumerate(STATES):
        if compatible(s, event.pins):
            names = spellings(s, event.notes)
            if names is not None:
                out[ix] = (sum(name != token for name, (token, _) in zip(names, event.notes)), names)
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
    conditions = [(token, lambda s, n=((token, pitch),): spellings(s, n) is not None)
                  for token, pitch in event.notes]
    conditions += [(f"pin {ORDER[i]}{ACC[p] or 'n'}", lambda s, i=i, p=p: s[i] == p)
                   for i, p in event.pins.items()]
    core = conditions.copy()
    for condition in conditions:
        others = [c for c in core if c is not condition]
        if not any(all(check(s) for _, check in others) for s in STATES):
            core = others
    return [name for name, _ in core]


def compile_plan(data):
    title, initial, events = read_score(data)
    costs = {initial: (0, 0)}
    parents = []
    for ix, event in enumerate(events, 1):
        targets = candidates(event)
        failure = {"status": "infeasible", "title": title, "index": ix, "cue": event.cue}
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
        rows.append({"cue": event.cue, "written": [s for s, _ in event.notes],
                     "play": spellings(state, event.notes), "setting": setting_text(state),
                     "diagram": diagram(state), "moves": moves(old, state),
                     "foot_steps": list(foot_steps(old, state)), "slots": event.slots})
    return {"status": "ok", "title": title, "initial": setting_text(STATES[initial]),
            "notches": total, "respellings": replacements, "events": rows}


def chart(result):
    if result["status"] != "ok":
        title = f"UNPLAYABLE   {result['title']} / {result['cue']} (event {result['index']})"
        if result["reason"] == "chord":
            return title + "\nNo pedal setting satisfies: " + ", ".join(result["conflicting_conditions"])
        return (title + f"\nNeeds {result['minimum_slots_here']} incoming slots per foot;"
                f" allowed {result['slots']}.\n{result['from']}  →  {result['to']}"
                f"\nPrefix states {result['reachable_before']} · chord settings {result['compatible_here']}")
    lines = [result["title"], f"Initial  {result['initial']}", "Key      ^ flat   - natural   v sharp   | feet",
             f"Total    {result['notches']} notches · {result['respellings']} respellings"]
    for ix, row in enumerate(result["events"], 1):
        notes = " ".join(row["play"]) or "(rest)"
        changes = [f"{a}→{b}" for a, b in zip(row["written"], row["play"]) if a != b]
        lines.extend(["", f"{ix:02}  {row['cue']}   {notes}", f"    {row['diagram']}   {row['setting']}",
                      f"    Before attack: {', '.join(row['moves']) or 'hold'}"
                      f"   L/R {row['foot_steps'][0]}/{row['foot_steps'][1]} of {row['slots']} slots each"])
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
