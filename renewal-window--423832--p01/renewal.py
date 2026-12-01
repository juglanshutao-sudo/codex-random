"""Stationary lattice event-window experiments. See README.md for sampling conventions."""
import argparse
import csv
import json
import math
import platform
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

import numpy as np


@dataclass(frozen=True)
class Model:
    name: str
    durations: tuple
    probabilities: tuple
    persistence: float = 0

    @property
    def mean(self):
        return sum(d * p for d, p in zip(self.durations, self.probabilities))


MODELS = (
    Model("regular_iid", (3, 5), (.5, .5)),
    Model("mixed_iid", (2, 5, 14), (.5, .25, .25)),
    Model("mixed_persistent", (2, 5, 14), (.5, .25, .25), .8),
)
WIDTHS = (8, 16, 32)
METHODS = ("point_oracle", "complete", "corrected", "exposure_count")
SEED = 42383201


def safe_ratio(num, den):
    den = np.asarray(den, dtype=float)
    return np.divide(num, den, out=np.full_like(den, np.nan), where=den > 0)


def gap_estimates(counts, durations, width):
    """Counts are complete observations of the displayed lengths; one row per pool."""
    durations = np.asarray(durations)
    placements = width - durations + 1
    inverse = np.divide(1., placements, out=np.zeros_like(placements, dtype=float),
                        where=placements > 0)
    return (safe_ratio(counts @ durations, counts.sum(axis=-1)),
            safe_ratio(counts @ (durations * inverse), counts @ inverse))


def simulate(model, width, reps, windows, rng):
    """Simulate independent equilibrium windows. The sampled site is tick zero."""
    lengths = np.array(model.durations)
    p = np.array(model.probabilities)
    total = reps * windows
    states = rng.choice(len(p), total, p=p * lengths / model.mean)
    d = lengths[states]
    left = -rng.integers(d)
    point = d.reshape(reps, windows).mean(axis=1)
    right = left + d
    counts = np.zeros((reps, len(p)), dtype=int)
    events = np.zeros(reps, dtype=int)
    ids = np.arange(total)
    while True:
        inside = right <= width
        if not inside.any():
            break
        ids, left, right, states = ids[inside], left[inside], right[inside], states[inside]
        groups = ids // windows
        # right starts positive (age is in 0..d-1); each accepted right endpoint
        # is counted exactly once in (0,W], even if its left endpoint is hidden.
        np.add.at(events, groups, 1)
        whole = left >= 0
        np.add.at(counts, (groups[whole], states[whole]), 1)
        fresh = rng.choice(len(p), len(ids), p=p)
        if model.persistence:
            repeat = rng.random(len(ids)) < model.persistence
            fresh[repeat] = states[repeat]
        states = fresh
        left, right = right, right + lengths[states]
    complete, corrected = gap_estimates(counts, lengths, width)
    return dict(point_oracle=point, complete=complete, corrected=corrected,
                exposure_count=safe_ratio(width * windows, events)), events


def theoretical_targets(model, width):
    lengths = np.array(model.durations)
    p = np.array(model.probabilities)
    weights = p * np.maximum(0, width - lengths + 1)
    visible = lengths <= width
    return dict(point_oracle=float(p @ lengths**2 / model.mean),
                complete=float(np.average(lengths, weights=weights)) if weights.any() else None,
                corrected=float(np.average(lengths[visible], weights=p[visible])) if visible.any() else None,
                exposure_count=model.mean)


def summarize(values, truth, target):
    kept = values[np.isfinite(values)]
    if len(kept) < 2:
        return dict(available=len(kept), unavailable=len(values)-len(kept),
                    mean=None if len(kept)==0 else float(kept[0]), bias=None, sd=None,
                    mcse=None, rmse=None, large_pool_target=target)
    sd = float(kept.std(ddof=1))
    return dict(available=len(kept), unavailable=len(values) - len(kept),
                mean=float(kept.mean()), bias=float(kept.mean() - truth), sd=sd,
                mcse=sd / math.sqrt(len(kept)), rmse=float(np.sqrt(np.mean((kept - truth)**2))),
                large_pool_target=target)


def write_table(path, rows):
    with path.open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def json_text(data):
    return json.dumps(data, indent=2, allow_nan=False, ensure_ascii=False) + "\n"


def check_hypotheses(rows):
    indexed = {(r["model"], r["width"], r["method"]): r for r in rows}
    def mixed(w, m):
        return indexed["mixed_iid", w, m]
    def check(name, measured, passed):
        return dict(hypothesis=name, measured=measured, supported=bool(passed))
    a, b = abs(mixed(16, "corrected")["bias"]), abs(mixed(16, "complete")["bias"])
    c = mixed(8, "corrected")["mean"]
    d = max(abs(r["bias"]) for r in rows if r["method"] == "exposure_count")
    e = indexed["mixed_persistent",32,"exposure_count"]["sd"] / mixed(32,"exposure_count")["sd"]
    return [check("H1", [a,b], a<=.20 and b>=.80),
            check("H2", [c, 5.75-c], abs(c-3)<=.15 and 5.75-c>=1.5),
            check("H3", d, d<=.30), check("H4", e, e>=1.2)]


def study(out, reps, windows, seed):
    out.mkdir(exist_ok=True, parents=True)
    rows, raw = [], []
    for mi, model in enumerate(MODELS):
        for width in WIDTHS:
            rng = np.random.default_rng(np.random.SeedSequence([seed, mi, width]))
            estimates, events = simulate(model, width, reps, windows, rng)
            targets = theoretical_targets(model, width)
            for method, values in estimates.items():
                rows.append(dict(model=model.name, width=width, method=method,
                                 truth=model.mean, **summarize(values, model.mean, targets[method])))
            for rep in range(reps):
                raw.append(dict(model=model.name, width=width, replicate=rep+1,
                                event_count=int(events[rep]),
                                **{k: float(v[rep]) if np.isfinite(v[rep]) else None
                                   for k,v in estimates.items()}))
    write_table(out/"summary.csv", rows)
    write_table(out/"replicates.csv", raw)
    default_design = (seed, reps, windows) == (SEED,400,96)
    findings = check_hypotheses(rows) if default_design else None
    report = dict(seed=seed, replicates=reps, windows_per_rep=windows, widths=WIDTHS,
                  models=[m.__dict__ for m in MODELS], python=platform.python_version(),
                  numpy=np.__version__, bit_generator="PCG64", preregistered=default_design,
                  hypotheses=findings)
    (out/"run.json").write_text(json_text(report), encoding="utf8")
    return report


def observe(data):
    width = data.get("width")
    windows = data.get("windows")
    if type(width) is not int or width <= 0 or not isinstance(windows,list) or not windows:
        raise ValueError("Give a positive integer width and a nonempty list of windows.")
    counts, events = Counter(), 0
    for i, ticks in enumerate(windows):
        if not isinstance(ticks,list) or any(type(t) is not int or not 0<=t<=width for t in ticks):
            raise ValueError(f"Window {i+1} must contain integer event ticks in [0,width].")
        if any(b<=a for a,b in zip(ticks,ticks[1:])):
            raise ValueError(f"Window {i+1} event times must strictly increase.")
        counts.update(b-a for a,b in zip(ticks,ticks[1:]))
        events += sum(t>0 for t in ticks)
    # User-supplied integer tick values need not fit an int64 accumulator.
    pairs = sum(counts.values())
    total = sum(d * count for d, count in counts.items())
    weights = {d: Fraction(count, width - d + 1) for d, count in counts.items()}
    weighted_count = sum(weights.values())
    exposure = width * len(windows)
    return dict(windows=len(windows), empty=sum(not w for w in windows), width=width,
                exposure=exposure, event_count=events, complete_gap_histogram=dict(sorted(counts.items())),
                complete=total / pairs if pairs else None,
                corrected=float(sum(d * w for d, w in weights.items()) / weighted_count)
                if weighted_count else None,
                exposure_count=exposure/events if events else None)


def signature_law(pmf, width):
    """Exact probabilities for each complete list of events in [0,width], iid gaps."""
    mean = sum(d*p for d,p in pmf.items())
    law = Counter()
    def after(prefix, probability):
        stop = Fraction(0)
        for d,p in pmf.items():
            tick = prefix[-1] + d
            if tick <= width:
                after(prefix+(tick,), probability*p)
            else:
                stop += p
        if stop:
            law[prefix] += probability*stop
    # P(first event at j) = P(D>j)/mu for j>=0; mass after W gives no events.
    for j in range(max(pmf)):
        probability = sum(p for d,p in pmf.items() if d>j)/mean
        if j<=width:
            after((j,),probability)
        else:
            law[()] += probability
    return law


def witness(width):
    A = {2:Fraction(3,5),5:Fraction(1,5),24:Fraction(1,5)}
    B = {2:Fraction(3,5),5:Fraction(1,5),20:Fraction(1,10),28:Fraction(1,10)}
    a,b = signature_law(A,width),signature_law(B,width)
    keys = set(a)|set(b)
    tv = sum(abs(a[k]-b[k]) for k in keys)/2
    # Exhibit the observations behind the distance: each row is a whole
    # finite-window event pattern with its exact stationary probability.
    def strongest(direction):
        signature = max(sorted(keys), key=lambda k: direction * (a[k] - b[k]))
        if a[signature] == b[signature]:
            return None
        return dict(events=list(signature), mass_A=str(a[signature]), mass_B=str(b[signature]))

    return dict(width=width, signature_count=len(keys), probability_mass=[str(sum(a.values())),str(sum(b.values()))],
                total_variation=str(tv), best_equal_prior_accuracy=str((1 + tv) / 2),
                favors_A=strongest(1), favors_B=strongest(-1), mean=[str(sum(d*p for d,p in m.items())) for m in (A,B)],
                second_moment=[str(sum(d*d*p for d,p in m.items())) for m in (A,B)])


def first_distinguishing_width(limit):
    for width in range(1, limit + 1):
        row = witness(width)
        if row["total_variation"] != "0":
            return dict(searched_through=width, first_distinguishable=width, evidence=row)
    return dict(searched_through=limit, first_distinguishable=None, evidence=None)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cmd = cli.add_subparsers(dest="command",required=True)
    s = cmd.add_parser("study",help="run the registered factorial simulation")
    s.add_argument("--out",required=True,type=Path)
    s.add_argument("--replicates",type=int,default=400)
    s.add_argument("--windows",type=int,default=96)
    s.add_argument("--seed",type=int,default=SEED)
    o = cmd.add_parser("observe",help="analyze closed integer windows from a JSON file")
    o.add_argument("file",type=Path)
    w = cmd.add_parser("witness",help="compare exact stationary window pattern probabilities")
    w.add_argument("--width",type=int,default=8,choices=range(1,25),metavar="1..24")
    search = cmd.add_parser("detect", help="find the shortest window distinguishing the two specified tail laws")
    search.add_argument("--through", type=int, default=24, choices=range(1, 25), metavar="1..24")
    args = cli.parse_args()
    try:
        if args.command=="study":
            if args.replicates<2 or args.windows<1 or args.seed<0:
                raise ValueError("Use at least 2 replicates, 1 window, and a nonnegative seed.")
            result=study(args.out,args.replicates,args.windows,args.seed)
        elif args.command=="observe":
            data=json.loads(args.file.read_text(encoding="utf8"))
            if not isinstance(data,dict):
                raise ValueError("Input must be a JSON object.")
            result=observe(data)
        elif args.command == "detect":
            result = first_distinguishing_width(args.through)
        else:
            result=witness(args.width)
        print(json_text(result),end="")
    except (ValueError, OSError, OverflowError) as exc:
        cli.error(str(exc))


if __name__=="__main__":
    main()
