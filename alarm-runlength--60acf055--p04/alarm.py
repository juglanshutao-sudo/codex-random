#!/usr/bin/env python3
"""First-alarm probabilities for finite Bernoulli shifts; Python standard library."""
import argparse
import csv
import json
import re
import shutil
import sys
import tempfile
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal, localcontext
from fractions import Fraction
from pathlib import Path


def integer(x, label):
    if type(x) is not int or x < 1:
        raise ValueError(f"{label} must be a positive integer")
    return x


def probability(x, label):
    try:
        if type(x) not in (int, str, Decimal):
            raise ValueError
        if isinstance(x, str) and "/" in x:
            # Decimal converts exact integer strings without changing the interpreter's
            # process-wide int/string digit limit. Reject fractional ratio components.
            ratio = re.fullmatch(r"([+-]?\d(?:_?\d)*)\s*/\s*(\d(?:_?\d)*)", x.strip())
            if ratio is None:
                raise ValueError
            p = Fraction(int(Decimal(ratio[1])), int(Decimal(ratio[2])))
        else:
            p = Fraction(x)
        if not 0 <= p <= 1:
            raise ValueError
        return p
    except (ValueError, OverflowError, ZeroDivisionError):
        raise ValueError(f"{label} must be a probability in [0,1]") from None


def values(data, key, convert):
    items = data[key]
    if not isinstance(items, list) or not items:
        raise ValueError(f"{key} needs a nonempty list")
    return sorted({convert(x, key) for x in items})


@dataclass(frozen=True)
class Rule:
    family: str
    threshold: int | None  # None is the no-alarm endpoint.
    up: int
    down: int

    def next(self, state, defect):
        if self.family == "run":
            return state + 1 if defect else 0
        return state + self.up if defect else max(0, state - self.down)

    @property
    def label(self):
        return self.threshold if self.threshold is not None else "off"


@dataclass
class Design:
    horizon: int
    start: int
    p0: Fraction
    budget: Fraction
    rules: dict
    ps: list
    lengths: list
    focus: tuple


def read_design(path):
    data = json.loads(path.read_text(encoding="utf-8"), parse_float=Decimal)
    if not isinstance(data, dict):
        raise ValueError("config must be an object")
    horizon = integer(data["horizon"], "horizon")
    start = integer(data["start"], "start")
    up = integer(data["up"], "up")
    down = integer(data["down"], "down")
    rules = {}
    for family in ("cusum", "run"):
        thresholds = values(data, family + "_thresholds", integer)
        rules[family] = [Rule(family, h, up, down) for h in [*thresholds, None]]
    ps = values(data, "probabilities", probability)
    lengths = values(data, "lengths", integer)
    if start + max(lengths) - 1 > horizon:
        raise ValueError("every window must end within the horizon (start is 1-based)")
    focus = data["focus"]
    if not isinstance(focus, dict):
        raise ValueError("focus must be an object with p and length")
    p = probability(focus["p"], "focus.p")
    length = integer(focus["length"], "focus.length")
    if p not in ps or length not in lengths:
        raise ValueError("focus must be on the probability × length grid")
    return Design(horizon, start, probability(data["p0"], "p0"),
                  probability(data["budget"], "budget"), rules, ps, lengths, (p, length))


def schedule(d, p, length):
    return [p if d.start <= t < d.start + length else d.p0
            for t in range(1, d.horizon + 1)]


@dataclass
class Profile:
    events: list
    survival: list  # index zero is P(alarm time > 0) = 1


def propagate(rule, probabilities):
    # At a given time all live masses have the same integer denominator.
    zero, one = Fraction(0), Fraction(1)
    if rule.threshold is None:
        return Profile([zero] * len(probabilities), [one] * (len(probabilities) + 1))
    live = {0: 1}
    denom = 1
    events, survival = [], [one]
    for p in probabilities:
        hit = 0
        following = defaultdict(int)
        for score, mass in live.items():
            for bit, weight in ((True, p.numerator), (False, p.denominator - p.numerator)):
                if not weight:
                    continue
                new_score = rule.next(score, bit)
                if new_score >= rule.threshold:
                    hit += mass * weight
                else:
                    following[new_score] += mass * weight
        denom *= p.denominator
        events.append(Fraction(hit, denom))
        survival.append(Fraction(sum(following.values()), denom))
        live = following
    return Profile(events, survival)


def metrics(profile, start, length):
    before = profile.survival[start - 1]
    after = profile.survival[start + length - 1]
    event = before - after
    return dict(early=1 - before, entered=before, window=event,
                conditional=event / before if before else None,
                miss_conditional=after / before if before else None,
                late=after - profile.survival[-1], no_alarm=profile.survival[-1])


def prepare(d):
    null = {rule: propagate(rule, [d.p0] * d.horizon)
            for rules in d.rules.values() for rule in rules}
    risk = {r: 1 - v.survival[-1] for r, v in null.items()}
    selected, above = {}, {}
    for family, rules in d.rules.items():
        i = next(i for i, r in enumerate(rules) if risk[r] <= d.budget)
        selected[family] = rules[i]
        above[family] = rules[i - 1] if i else None
    return null, risk, selected, above


def frontier(rows):
    # Group equal costs before testing dominance. Equal operating points may tie.
    groups = defaultdict(list)
    for i, row in enumerate(rows):
        if row["conditional"] is not None:
            groups[row["null_fa"]].append((row["conditional"], i))
    best = Fraction(-1)
    kept = set()
    for cost in sorted(groups):
        group = groups[cost]
        maximum = max(score for score, _ in group)
        if maximum > best:
            kept.update(i for score, i in group if score == maximum)
            best = maximum
    return kept


def order(c, r):
    if c is None or r is None:
        return "undefined"
    if c == r:
        return "tie"
    return "cusum" if c > r else "run"


def exact_text(x):
    # Decimal(int) is exact regardless of the active decimal context precision.
    numerator = str(Decimal(x.numerator))
    if x.denominator == 1:
        return numerator
    return numerator + "/" + str(Decimal(x.denominator))


def display(x, exact=False):
    if isinstance(x, Fraction):
        if exact:
            return exact_text(x)
        with localcontext() as ctx:
            ctx.prec = 16
            return str(Decimal(x.numerator) / Decimal(x.denominator))
    return "" if x is None else x


def save_csv(path, rows, exact):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: display(v, exact) for k, v in row.items()})


def calibrate(d, risk, selected, above):
    rows = []
    for family, rule in selected.items():
        neighbor = above[family]
        rows.append(dict(family=family, threshold=rule.label, null_fa=risk[rule],
                         slack=d.budget - risk[rule],
                         above_threshold=neighbor.label if neighbor else None,
                         above_null_fa=risk[neighbor] if neighbor else None))
    return rows


def scan(d, null, risk, selected):
    candidates, grid, timeline = [], [], []
    for p in d.ps:
        for length in d.lengths:
            ps = schedule(d, p, length)
            rows, chosen = [], {}
            for rule in risk:
                profile = null[rule] if p == d.p0 else propagate(rule, ps)
                row = dict(p=p, length=length, family=rule.family, threshold=rule.label,
                           selected=int(rule == selected[rule.family]),
                           null_fa=risk[rule], **metrics(profile, d.start, length))
                rows.append(row)
                if row["selected"]:
                    chosen[rule.family] = row["conditional"]
                    if (p, length) == d.focus:
                        for mode, curve in (("null", null[rule]), ("pulse", profile)):
                            for t, mass in enumerate(curve.events, 1):
                                timeline.append(dict(family=rule.family, threshold=rule.label,
                                                     schedule=mode, t=t,
                                                     p=d.p0 if mode == "null" else ps[t-1],
                                                     first_alarm=mass, alive_after=curve.survival[t]))
            keep = frontier(rows)
            for i, row in enumerate(rows):
                row["pareto"] = int(i in keep)
            c, r = chosen["cusum"], chosen["run"]
            grid.append(dict(p=p, length=length, cusum=c, run=r,
                             cusum_minus_run=c-r if c is not None and r is not None else None,
                             higher=order(c, r)))
            candidates.extend(rows)
    return candidates, grid, timeline


def stable_interval(risk, selected, above):
    lower = max(risk[r] for r in selected.values())
    ends = [risk[r] for r in above.values() if r is not None]
    return lower, min(ends) if ends else Fraction(1), not ends


def study(d, path, dest, exact):
    if dest is not None and (dest.exists() or dest.is_symlink()):
        raise ValueError(f"choose a new output directory; {dest} already exists")
    null, risk, selected, above = prepare(d)
    calibration = calibrate(d, risk, selected, above)
    candidates, grid, timeline = scan(d, null, risk, selected)
    lower, upper, closed_upper = stable_interval(risk, selected, above)
    bounds = {"lower": exact_text(lower), "lower_inclusive": True,
              "upper": exact_text(upper), "upper_inclusive": closed_upper}
    bracket = "]" if closed_upper else ")"
    if dest is not None:
        dest.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=dest.parent) as work:
            stage = Path(work) / "results"
            stage.mkdir()
            for name, rows in (("calibration", calibration), ("candidates", candidates),
                               ("grid", grid), ("timeline", timeline)):
                save_csv(stage / (name + ".csv"), rows, exact)
            (stage / "budget-interval.json").write_text(
                json.dumps(bounds, indent=2) + "\n", encoding="utf-8")
            shutil.copyfile(path, stage / "input.json")
            stage.rename(dest)
    print(f"Null budget {display(d.budget)} across {d.horizon} inspections; "
          f"change starts at inspection {d.start}.")
    for row in calibration:
        print(f"{row['family']:5} threshold {row['threshold']}: risk {display(row['null_fa'])}, "
              f"next more sensitive risk {display(row['above_null_fa']) or 'none'}")
    if not exact:
        print(f"Approximate budget interval: [{display(lower)}, {display(upper)}{bracket}.")
    print(f"Exact budget interval (copy endpoints as strings): [{bounds['lower']}, {bounds['upper']}{bracket}.")
    focus = next(x for x in grid if (x["p"], x["length"]) == d.focus)
    print(f"Focus p={display(focus['p'])}, length={focus['length']}; conditional detection:")
    print(f"  cusum {display(focus['cusum'])}, run {display(focus['run'])}, higher {focus['higher']}")
    if dest is not None:
        print(f"Wrote {len(grid)} scenarios, {len(candidates)} candidate rows and "
              f"{len(timeline)} focus timeline rows to {dest}.")


def trace(d, bits, h, k):
    if not bits or any(b not in '01' for b in bits):
        raise ValueError("bits must be a nonempty sequence of 0 (good) and 1 (defect)")
    if len(bits) > d.horizon:
        raise ValueError("trace exceeds the configured inspection horizon")
    rules = [Rule(f, integer(v, f), d.rules[f][0].up, d.rules[f][0].down)
             for f, v in (("cusum", h), ("run", k))]
    states = [0, 0]
    stopped = [False, False]
    print("t,defect,cusum,run")
    for t, bit in enumerate(bits, 1):
        fields = []
        for j, rule in enumerate(rules):
            if stopped[j]:
                fields.append("stopped")
                continue
            states[j] = rule.next(states[j], bit == "1")
            stopped[j] = states[j] >= rule.threshold
            fields.append(str(states[j]) + ("*" if stopped[j] else ""))
        print(t, bit, *fields, sep=",")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    s = sub.add_parser("study", help="calibrate on the null and scan all pulse scenarios")
    s.add_argument("config", type=Path)
    s.add_argument("--out", type=Path, help="new directory for CSVs and a copy of the input")
    s.add_argument("--fractions", action="store_true", help="write exact rational probabilities in CSVs")
    t = sub.add_parser("trace", help="inspect scores on one observed path; * marks first alarm")
    t.add_argument("config", type=Path)
    t.add_argument("bits")
    t.add_argument("--cusum", type=int, required=True)
    t.add_argument("--run", type=int, required=True)
    args = parser.parse_args()
    try:
        d = read_design(args.config)
        if args.command == "study":
            study(d, args.config, args.out, args.fractions)
        else:
            trace(d, args.bits, args.cusum, args.run)
    except (KeyError, ValueError, OSError) as exc:
        parser.exit(2, f"input/output error: {exc}\n")


if __name__ == "__main__":
    main()
