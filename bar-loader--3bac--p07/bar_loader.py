"""Plan symmetric sleeve changes across a declared series of barbell totals."""
import argparse
from bisect import bisect_left
from collections import Counter
from dataclasses import dataclass
from itertools import product
import json
from math import prod
from pathlib import Path
import re
import sys

COLLAR = -1
CONFIG_LIMIT = 250_000
MASS = re.compile(r"[0-9]{1,7}(?:\.[0-9]{1,3})?\Z")


def weight(value, field):
    if type(value) not in (str, int) or not MASS.fullmatch(str(value)):
        raise ValueError(f"{field} needs a nonnegative decimal with up to 7 whole and 3 fractional digits")
    whole, _, frac = str(value).partition(".")
    return int(whole) * 1000 + int(frac.ljust(3, "0"))


def display(ticks):
    whole, frac = divmod(ticks, 1000)
    return f"{whole}.{frac:03d}".rstrip("0").rstrip(".") if frac else str(whole)


def fields(obj, required, optional=()):
    if not isinstance(obj, dict):
        raise ValueError("expected a JSON object")
    missing = set(required).difference(obj)
    unknown = set(obj).difference(required, optional)
    if missing or unknown:
        raise ValueError(f"missing fields {sorted(missing)}, unknown fields {sorted(unknown)}")


def unique(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError(f"duplicate field {k}")
        out[k] = v
    return out


@dataclass
class Session:
    unit: str
    bar: int
    collar: int
    inventory: dict
    targets: list
    start: tuple
    policy: str
    outside_max: int

    @classmethod
    def parse(cls, obj):
        fields(obj, ("unit", "bar", "collar_each", "inventory", "targets"),
               ("start", "policy", "outside_max"))
        if obj["unit"] not in ("kg", "lb"):
            raise ValueError("unit must be kg or lb")
        bar = weight(obj["bar"], "bar")
        if not bar:
            raise ValueError("bar must be positive")
        collar = weight(obj["collar_each"], "collar_each")
        outside = weight(obj.get("outside_max", 0), "outside_max")
        rows = obj["inventory"]
        if not isinstance(rows, list) or len(rows) > 20:
            raise ValueError("inventory must be a list of at most 20 plate sizes")
        stock = {}
        for row in rows:
            fields(row, ("plate", "pairs"))
            mass = weight(row["plate"], "plate")
            n = row["pairs"]
            if not mass or mass in stock:
                raise ValueError("plate sizes must be positive and distinct")
            if type(n) is not int or not 0 <= n <= 64:
                raise ValueError("pairs must be a whole number from 0 to 64")
            stock[mass] = n
        if sum(stock.values()) > 64 or prod(n + 1 for n in stock.values()) > CONFIG_LIMIT:
            raise ValueError("rack exceeds exact solver limit (64 pairs and 250000 count combinations)")
        stock = dict(sorted(stock.items(), reverse=True))
        goals = obj["targets"]
        if not isinstance(goals, list) or not 1 <= len(goals) <= 100:
            raise ValueError("targets must be a list of 1 to 100 totals")
        targets = [weight(t, "target") for t in goals]
        start = obj.get("start", [])
        if not isinstance(start, list) or len(start) > 64:
            raise ValueError("start must list plates on one sleeve from inside to outside")
        start = tuple(weight(p, "start plate") for p in start)
        if start != tuple(sorted(start, reverse=True)) or any(n > stock.get(p, 0) for p, n in Counter(start).items()):
            raise ValueError("start must fit inventory and descend from inside to outside")
        policy = obj.get("policy", "fewest-plates")
        if policy not in ("fewest-plates", "free-choice", "heaviest-first"):
            raise ValueError("policy must be fewest-plates, heaviest-first or free-choice")
        return cls(obj["unit"], bar, collar, stock, targets, start, policy, outside)

    @property
    def base(self):
        return self.bar + 2 * self.collar

    def sleeve(self, plates):
        split = next((i for i, p in enumerate(plates) if p <= self.outside_max), len(plates))
        return plates[:split] + (COLLAR,) + plates[split:]


def read_session(path):
    def invalid(value):
        raise ValueError(f"invalid JSON number {value}")
    raw = Path(path).read_text(encoding="utf-8")
    return Session.parse(json.loads(raw, object_pairs_hook=unique, parse_float=str, parse_constant=invalid))


def catalog(session):
    candidates = {total: [] for total in session.targets}
    reachable = set()
    sizes = tuple(session.inventory)
    for counts in product(*(range(n + 1) for n in session.inventory.values())):
        total = session.base + 2 * sum(mass * count for mass, count in zip(sizes, counts))
        reachable.add(total)
        if total not in candidates:
            continue
        choices = candidates[total]
        if session.policy == "fewest-plates" and choices:
            n = sum(counts) + 1  # Each physical stack includes its collar.
            if n > len(choices[0]):
                continue
            if n < len(choices[0]):
                choices.clear()
        plates = tuple(mass for mass, count in zip(sizes, counts) for _ in range(count))
        sleeve = session.sleeve(plates)
        if session.policy == "heaviest-first" and choices:
            old_plates = tuple(p for p in choices[0] if p != COLLAR)
            if old_plates >= plates:
                continue
            choices.clear()
        choices.append(sleeve)
    return candidates, sorted(reachable)


def change(old, new):
    common = 0
    for a, b in zip(old, new):
        if a != b:
            break
        common += 1
    return ([("remove", item) for item in reversed(old[common:])] +
            [("add", item) for item in new[common:]])


def prefixes(stack):
    collars = 0
    yield (), 0, 0
    for i, mass in enumerate(stack, 1):
        collars += int(mass == COLLAR)
        yield stack[:i], i - collars, collars


def next_layer(previous, costs, choices):
    # Each prefix stores the cheapest origin if that prefix were the meeting point.
    origins = {}
    for index, (stack, (p, c)) in enumerate(zip(previous, costs)):
        entry = (p + len(stack) - 1, c + 1, index)
        for prefix, _, _ in prefixes(stack):
            if prefix not in origins or entry < origins[prefix]:
                origins[prefix] = entry

    parents, new_costs = [], []
    for stack in choices:
        options = []
        for prefix, plates, collars in prefixes(stack):
            if prefix not in origins:
                break
            p, c, index = origins[prefix]
            options.append((p + len(stack) - 1 - 2 * plates, c + 1 - 2 * collars, index))
        p, c, index = min(options)
        parents.append(index)
        new_costs.append((p, c))
    return parents, new_costs


def optimum(session, candidates):
    previous = [session.sleeve(session.start)]
    costs = [(0, 0)]
    history = []
    last_total = None
    for total in session.targets:
        choices = candidates[total]
        if total == last_total:
            choices = previous
            # Repeated requests can retain the exact stack and all preceding costs.
            parents = range(len(choices))
        elif not history and previous[0] in choices:
            choices = previous
            parents = [0]
        else:
            parents, costs = next_layer(previous, costs, choices)
        history.append((choices, parents))
        previous = choices
        last_total = total
    index = min(range(len(costs)), key=costs.__getitem__)
    best = costs[index]
    path = []
    for choices, parents in reversed(history):
        path.append(choices[index])
        index = parents[index]
    return list(reversed(path)), best


def labels(stack):
    return ["collar" if p == COLLAR else display(p) for p in stack]


def plan(session):
    candidates, reachable = catalog(session)
    problems = []
    for no, target in enumerate(session.targets, 1):
        if not candidates[target]:
            i = bisect_left(reachable, target)
            problems.append({"attempt": no, "target": display(target),
                             "below": display(reachable[i-1]) if i else None,
                             "above": display(reachable[i]) if i < len(reachable) else None})
    if problems:
        return {"status": "infeasible", "unit": session.unit, "unreachable": problems}
    path, (p, c) = optimum(session, candidates)
    old = session.sleeve(session.start)
    report = {"status": "ok", "unit": session.unit, "policy": session.policy,
              "bar": display(session.bar), "collar_each": display(session.collar),
              "outside_max": display(session.outside_max), "initial_sleeve": labels(old),
              "plate_pair_moves": p, "individual_plate_moves": 2 * p, "collar_pair_moves": c,
              "attempts": []}
    for target, stack in zip(session.targets, path):
        counts = Counter(stack)
        actions = [{"operation": operation, "item": labels([mass])[0]} for operation, mass in change(old, stack)]
        left = labels(stack)
        report["attempts"].append({"target": display(target), "left": left, "right": left.copy(),
                                   "actions_both_sides": actions,
                                   "spare_pairs": {display(m): n - counts[m] for m, n in session.inventory.items()}})
        old = stack
    return report


def render(report):
    unit = report["unit"]
    if report["status"] == "infeasible":
        lines = ["NO EXACT PLAN  •  nearest attainable totals"]
        for item in report["unreachable"]:
            low = item["below"] if item["below"] is not None else "none"
            high = item["above"] if item["above"] is not None else "none"
            lines.append(f'Attempt {item["attempt"]} / {item["target"]} {unit}   below {low}   above {high}')
        return "\n".join(lines)
    lines = [f'BAR LOADER  •  {unit}  •  {report["policy"]}',
             f'Bar {report["bar"]}   collar {report["collar_each"]} on each side',
             'Stacks read from the centre outward. Perform each change on both sides.',
             'Start   ' + ' | '.join(report["initial_sleeve"])]
    for i, attempt in enumerate(report["attempts"], 1):
        actions = [a["operation"] + " " + a["item"] for a in attempt["actions_both_sides"]]
        lines += ["", f'{i:02}   {attempt["target"]} {unit}',
                  '     ' + (' → '.join(actions) if actions else 'keep current load'),
                  '     L/R   ' + ' | '.join(attempt["left"]),
                  '     Spare pairs   ' + (', '.join(f'{m}×{n}' for m, n in attempt["spare_pairs"].items()) or 'none')]
    lines += ["", f'{report["plate_pair_moves"]} plate-pair moves ({report["individual_plate_moves"]} individual plates moved)'
                  f'   •   {report["collar_pair_moves"]} collar-pair moves']
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("session", help="JSON session path")
    ap.add_argument("--json", action="store_true", help="export a machine-readable report")
    args = ap.parse_args()
    try:
        result = plan(read_session(args.session))
    except (OSError, ValueError, RecursionError) as exc:
        print(f"bar-loader: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2) if args.json else render(result))
    return int(result["status"] == "infeasible")


if __name__ == "__main__":
    sys.exit(main())
