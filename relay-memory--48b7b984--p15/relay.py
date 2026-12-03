"""Exact discrete Preisach experiments. Only Python's standard library is used."""
import argparse
import csv
import json
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path


@dataclass(frozen=True)
class Relay:
    name: str
    beta: Fraction
    alpha: Fraction
    weight: Fraction


def rational(value):
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        raise ValueError('use integers or quoted rational numbers such as "3/2"')
    return Fraction(value)


def read_case(path):
    return parse_case(json.loads(Path(path).read_text(encoding="utf-8")))


def parse_case(data):
    if not isinstance(data, dict) or not isinstance(data.get("relays"), list) or not data["relays"]:
        raise ValueError("expected a nonempty relays array")
    relays = []
    names = set()
    for item in data["relays"]:
        if not isinstance(item, dict):
            raise ValueError("relay must be an object")
        name = item["id"]
        if not isinstance(name, str) or not name or name in names:
            raise ValueError("expected a nonempty unique relay id")
        names.add(name)
        r = Relay(name, rational(item["beta"]), rational(item["alpha"]), rational(item["weight"]))
        if r.beta >= r.alpha or r.weight <= 0:
            raise ValueError("expected beta < alpha and weight > 0")
        relays.append(r)
    if not isinstance(data.get("drive"), list) or not data["drive"]:
        raise ValueError("expected a nonempty drive array")
    drive = [rational(x) for x in data["drive"]]
    if drive[0] >= min(r.beta for r in relays):
        raise ValueError("initial field must be strictly below every lower threshold")
    loops = data.get("loops", [])
    if not isinstance(loops, list):
        raise ValueError("expected loops array")
    for pair in loops:
        if (not isinstance(pair, list) or len(pair) != 2
                or not all(type(i) is int for i in pair)
                or not 0 <= pair[0] < pair[1] < len(drive)
                or drive[pair[0]] != drive[pair[1]]):
            raise ValueError("loop indices must be ordered, in bounds, and at equal fields")
    return tuple(relays), drive, loops


def bits(state):
    return "".join(str(int(bit)) for bit in state)


def moment(relays, state):
    return sum(r.weight * (2 * bit - 1) for r, bit in zip(relays, state))


def baseline(relays, h):
    # Ascending major branch turns on at alpha, descending branch turns off at beta.
    return sum(r.weight * (int(h >= r.alpha) + int(h > r.beta) - 1) for r in relays)


def advance(relays, state, a, b):
    """Yield (field, state after all simultaneous flips, flip ids, integral from a)."""
    upwards = b > a
    groups = {}
    for i, r in enumerate(relays):
        if upwards and not state[i] and a < r.alpha <= b:
            groups.setdefault(r.alpha, []).append(i)
        elif b < a and state[i] and b <= r.beta < a:
            groups.setdefault(r.beta, []).append(i)
    current = list(state)
    previous = a
    integral = 0
    for h in sorted(groups, reverse=not upwards):
        integral += moment(relays, current) * (h - previous)
        changed = groups[h]
        for i in changed:
            current[i] = upwards
        yield h, tuple(current), tuple(relays[i].name for i in changed), integral
        previous = h
    if previous != b or not groups:
        integral += moment(relays, current) * (b - previous)
        yield b, tuple(current), (), integral


def push(stack, h):
    """Retain alternating extrema and current field. Virtual first approach is from -infinity."""
    if not stack:
        return [h], 0
    if h == stack[-1]:
        return list(stack), 0
    upwards = h > stack[-1]
    was_up = len(stack) == 1 or stack[-1] > stack[-2]
    out = list(stack)
    if upwards == was_up:
        out[-1] = h
    else:
        out.append(h)
    erased = 0
    while len(out) >= 3 and (h >= out[-3] if upwards else h <= out[-3]):
        del out[-3:-1]
        erased += 1
    return out, erased


def replay(relays, stack):
    """Most recent decisive field gives each relay's bit independently."""
    return tuple(next((h >= r.alpha for h in reversed(stack) if h <= r.beta or h >= r.alpha),
                      False) for r in relays)


def trace(relays, drive):
    state = tuple(False for _ in relays)
    stack = []
    endpoints, events = [], []
    total = 0
    for step, h in enumerate(drive):
        a = drive[step - 1] if step else h
        direction = "up" if h > a else "down" if h < a else "hold"
        old_total = total
        for at, state, flips, integral in advance(relays, state, a, h):
            total = old_total + integral
            events.append(dict(step=step, direction=direction, field=str(at), bits=bits(state),
                               flips=json.dumps(flips, ensure_ascii=False), M=str(moment(relays, state)),
                               integral=str(total)))
        stack, erased = push(stack, h)
        mirror = replay(relays, stack)
        endpoints.append(dict(step=step, field=str(h), bits=bits(state), M=str(moment(relays, state)),
                              baseline=str(baseline(relays, h)), stack=" ".join(map(str, stack)),
                              replay=bits(mirror), hamming=sum(x != y for x, y in zip(state, mirror)),
                              erased_pairs=erased, integral=str(total)))
    return endpoints, events


def write_csv(path, rows):
    with Path(path).open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def write_json(path, data):
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def simulate(source, destination):
    relays, drive, loops = read_case(source)
    endpoints, events = trace(relays, drive)
    measured = []
    for i, j in loops:
        a, b = endpoints[i], endpoints[j]
        diff = sum(x != y for x, y in zip(a["bits"], b["bits"]))
        signed = Fraction(b["integral"]) - Fraction(a["integral"])
        measured.append(dict(start=i, end=j, initial_bits=a["bits"], final_bits=b["bits"],
                             hamming=diff, integral_M_dH=str(signed),
                             absolute_closed_area=None if diff else str(abs(signed))))
    dest = Path(destination)
    dest.mkdir(parents=True, exist_ok=True)
    write_csv(dest / "events.csv", events)
    write_csv(dest / "endpoints.csv", endpoints)
    write_json(dest / "loops.json", measured)
    from plot_loop import draw
    draw(dest / "loop.svg", events, endpoints, relays)
    return measured


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="JSON relay population and drive")
    parser.add_argument("out", help="directory for CSV, loop diagnostics and SVG")
    args = parser.parse_args()
    try:
        print(json.dumps(simulate(args.input, args.out), indent=2))
    except (OSError, ValueError, KeyError, ZeroDivisionError) as exc:
        parser.exit(2, f"input/output error: {exc}\n")
