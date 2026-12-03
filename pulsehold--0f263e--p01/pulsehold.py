"""A reproducible experiment on releasing a shuttle at a timed transfer."""
import argparse
import csv
import json
import math
import random
import statistics
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, replace
from functools import lru_cache
from pathlib import Path

FIT_DAYS = 24
TUNE_DAYS = 24
TEST_DAYS = 32
PULSES = 24
T_975_DF31 = 2.039513446
RULES = ("depart", "fixed", "point", "adjusted", "distribution", "oracle")


@dataclass(frozen=True)
class Signal:
    eta: int
    quality: str
    transfers: int
    onboard: int
    rate: int  # people arriving at the downstream stop per minute


@dataclass(frozen=True)
class Pulse:
    day: int
    index: int
    signal: Signal
    arrival: int


@dataclass(frozen=True)
class Ledger:
    hold: int
    missed: int
    transfer: float
    ride: float
    downstream: float

    @property
    def total(self):
        return self.transfer + self.ride + self.downstream


def bounded(value, headway):
    return max(1 - headway, min(value, headway - 1))


def ledger(s, arrival, cap, headway):
    """The fixed following shuttle picks up transfers that miss this departure."""
    hold = min(cap, max(0, arrival))
    missed = s.transfers if arrival > cap else 0
    wait = headway - arrival if missed else max(0, -arrival)
    return Ledger(hold, missed, s.transfers * wait / 60, s.onboard * hold / 60,
                  s.rate * (hold / 60) ** 2)


def generate(seed, days, headway, error_scale, load_scale):
    pulses = []
    for day in range(days):
        rng = random.Random(f"{seed}|{day}")
        shared_delay = rng.choice((-15, 0, 0, 15))
        for index in range(PULSES):
            eta = rng.randrange(0, 136, 15)
            quality = rng.choice(("steady", "variable"))
            noise = rng.choice((-1, 0, 0, 0, 1) if quality == "steady" else (-4, -2, -1, 1, 2, 4))
            signal = Signal(eta, quality, rng.choice((0, 2, 4, 8, 16)),
                            round(load_scale * rng.choice((4, 12, 25, 40, 60))),
                            rng.choice((1, 3, 6, 9)))
            arrival = bounded(eta + round((shared_delay + 15 * noise) * error_scale), headway)
            pulses.append(Pulse(day, index, signal, arrival))
    return pulses


def scenario(pulse, shift, sparse, headway):
    s = pulse.signal
    if sparse:
        s = replace(s, transfers=int(s.transfers > 0))
    return replace(pulse, signal=s, arrival=bounded(pulse.arrival + shift, headway))


def cutoff_grid(max_hold):
    return tuple(sorted(set(range(0, max_hold + 1, 15)) | {max_hold}))


class Controller:
    def __init__(self, headway, max_hold, fit):
        self.headway = headway
        self.grid = cutoff_grid(max_hold)
        self.hist = defaultdict(Counter)
        for p in fit:
            self.hist[p.signal.quality][p.arrival - p.signal.eta] += 1
        self.fixed = 0
        self.offset = 0

    @lru_cache(maxsize=32768)
    def point(self, signal, arrival):
        # For exact T, the only potentially useful positive action is the first
        # cutoff that catches T. Later cutoffs give exactly the same departure.
        catch = next((cap for cap in self.grid if cap >= arrival), None)
        if catch is None or catch == 0:
            return 0
        if ledger(signal, arrival, catch, self.headway).total < ledger(signal, arrival, 0, self.headway).total:
            return catch
        return 0

    @lru_cache(maxsize=32768)
    def distribution(self, signal):
        def expected_cost(cap):
            return sum(count * ledger(signal, bounded(signal.eta + residual, self.headway),
                                      cap, self.headway).total
                       for residual, count in self.hist[signal.quality].items())
        return min(self.grid, key=expected_cost)

    def action(self, rule, p):
        s = p.signal
        # The observed door state is shared by every controller. Only oracle
        # can use a future numerical arrival when the feeder is still absent.
        if p.arrival <= 0 or not s.transfers or rule == "depart":
            return 0
        if rule == "fixed":
            return self.fixed
        if rule == "distribution":
            return self.distribution(s)
        if rule == "oracle":
            return self.point(s, p.arrival)
        if rule not in ("point", "adjusted"):
            raise ValueError(f"unknown rule: {rule}")
        offset = self.offset if rule == "adjusted" else 0
        return self.point(s, bounded(s.eta + offset, self.headway))

    def train(self, pulses):
        def tune(rule, field, values):
            def total_cost(value):
                setattr(self, field, value)
                return sum(ledger(p.signal, p.arrival, self.action(rule, p), self.headway).total for p in pulses)
            setattr(self, field, min(values, key=total_cost))
        tune("fixed", "fixed", self.grid)
        tune("adjusted", "offset", sorted(range(-60, 61, 15), key=lambda v: (abs(v), v)))
        return {r: statistics.mean(ledger(p.signal, p.arrival, self.action(r, p), self.headway).total
                                   for p in pulses) for r in RULES[:4]}


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def evaluate(label, pulses, model):
    daily, trace = [], []
    for rule in RULES:
        by_day = defaultdict(list)
        for p in pulses:
            cap = model.action(rule, p)
            costs = ledger(p.signal, p.arrival, cap, model.headway)
            by_day[p.day].append((p, costs))
            if p.day == 0:
                trace.append(dict(scenario=label, index=p.index, **asdict(p.signal), arrival=p.arrival,
                                  rule=rule, cap=cap, **asdict(costs), total=costs.total))
        for day, outcomes in by_day.items():
            costs = [c for _, c in outcomes]
            daily.append(dict(scenario=label, rule=rule, day=day, pulses=len(costs),
                              transfers=sum(p.signal.transfers for p, _ in outcomes),
                              missed=sum(c.missed for c in costs),
                              hold=statistics.mean(c.hold for c in costs),
                              transfer=statistics.mean(c.transfer for c in costs),
                              ride=statistics.mean(c.ride for c in costs),
                              downstream=statistics.mean(c.downstream for c in costs),
                              total=statistics.mean(c.total for c in costs)))
    return daily, trace


def summarize(daily, comparator):
    summary = []
    for label in dict.fromkeys(d["scenario"] for d in daily):
        scenario_days = [d for d in daily if d["scenario"] == label]
        baseline = {d["day"]: d["total"] for d in scenario_days if d["rule"] == comparator}
        for rule in RULES:
            rows = [d for d in scenario_days if d["rule"] == rule]
            differences = [d["total"] - baseline[d["day"]] for d in rows]
            delta = statistics.mean(differences)
            margin = T_975_DF31 * statistics.stdev(differences) / math.sqrt(len(differences))
            n = sum(d["transfers"] for d in rows)
            summary.append(dict(scenario=label, rule=rule,
                                **{k: statistics.mean(d[k] for d in rows)
                                   for k in ("total", "transfer", "ride", "downstream", "hold")},
                                missed_fraction=sum(d["missed"] for d in rows) / n if n else None,
                                comparator=comparator, delta=delta, low=delta-margin, high=delta+margin))
    return summary


def study(args):
    headway = args.headway
    opts = (headway, args.error_scale, args.load_scale)
    fit = generate(f"{args.seed}/fit", FIT_DAYS, *opts)
    tuning = generate(f"{args.seed}/tune", TUNE_DAYS, *opts)
    model = Controller(headway, args.max_hold, fit)
    tune_scores = model.train(tuning)
    comparator = min(tune_scores, key=tune_scores.get)
    test = generate(f"{args.seed}/test", TEST_DAYS, *opts)
    daily, trace = [], []
    raw = [dict(split=split, day=p.day, index=p.index, **asdict(p.signal), arrival=p.arrival)
           for split, rows in (("fit", fit), ("tune", tuning), ("test", test)) for p in rows]
    for label, shift, sparse in (("calibrated", 0, False), ("late_shift", args.shift, False),
                                 ("sparse", 0, True)):
        rows, decisions = evaluate(label, [scenario(p, shift, sparse, headway) for p in test], model)
        daily.extend(rows)
        trace.extend(decisions)
    results = summarize(daily, comparator)
    args.out.mkdir(parents=True, exist_ok=True)
    for name, rows in (("inputs", raw), ("days", daily), ("trace", trace), ("summary", results)):
        write_csv(args.out / f"{name}.csv", rows)
    primary = next(r for r in results if r["rule"] == "distribution" and r["scenario"] == "calibrated")
    manifest = {"parameters": {k: v for k, v in vars(args).items() if k != "out"},
                "days": [FIT_DAYS, TUNE_DAYS, TEST_DAYS], "pulses_per_day": PULSES,
                "grid_s": model.grid, "fixed_s": model.fixed, "offset_s": model.offset,
                "fit_residual_counts": model.hist, "tune_scores": tune_scores, "comparator": comparator,
                "main_claim_supported": primary["high"] < 0, "primary_delta": primary["delta"],
                "primary_ci95": [primary["low"], primary["high"]]}
    output = json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    (args.out / "fit.json").write_text(output, encoding="utf-8")
    print(f"Training selected {comparator} (fixed {model.fixed}s, adjusted offset {model.offset:+d}s).")
    for r in results:
        if r["rule"] == "distribution":
            print(f"{r['scenario']:12s} distribution - {comparator}: {r['delta']:+.2f} "
                  f"[{r['low']:+.2f}, {r['high']:+.2f}] passenger-min/pulse")
    print("Primary criterion:", "met" if manifest["main_claim_supported"] else "not met")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="command", required=True)
    exp = modes.add_parser("study", help="fit, tune, and compare on 32 unseen days")
    exp.add_argument("--seed", type=int, default=4101)
    exp.add_argument("--max-hold", type=int, default=120, help="maximum cutoff (s)")
    exp.add_argument("--headway", type=int, default=600, help="next shuttle departure (s)")
    exp.add_argument("--shift", type=int, default=60, help="unseen late_shift offset (s)")
    exp.add_argument("--error-scale", type=float, default=1.0, help="forecast-error amplitude")
    exp.add_argument("--load-scale", type=float, default=1.0, help="onboard passenger multiplier")
    exp.add_argument("--out", type=Path, required=True)
    one = modes.add_parser("score", help="audit a single observed pulse in seconds")
    for name in ("arrival", "cap", "transfers", "onboard", "rate"):
        one.add_argument("--" + name, required=True, type=int)
    one.add_argument("--headway", type=int, default=600)
    args = parser.parse_args()
    if args.command == "study":
        if not 0 <= args.max_hold < args.headway <= 86400:
            parser.error("require 0 <= max-hold < headway <= 86400")
        if not all(math.isfinite(v) and 0 <= v <= 100 for v in (args.error_scale, args.load_scale)):
            parser.error("error-scale and load-scale must be finite in [0,100]")
        study(args)
    else:
        if (not 0 <= args.cap < args.headway or not -args.headway < args.arrival < args.headway
                or min(args.transfers, args.onboard, args.rate) < 0):
            parser.error("require nonnegative counts, 0 <= cap < headway and |arrival| < headway")
        c = ledger(Signal(0, "", args.transfers, args.onboard, args.rate), args.arrival, args.cap, args.headway)
        print(json.dumps(dict(**asdict(c), total=c.total), indent=2))


if __name__ == "__main__":
    main()
