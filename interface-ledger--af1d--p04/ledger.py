"""Reproduce the locked experiment or inspect a single interface profile."""

import argparse
import csv
import json
import math
import sys
from dataclasses import asdict
from pathlib import Path
from statistics import median

from quadrature import METHODS, integrate

BUDGETS = (44, 76, 140, 268)
CENTERS = tuple((i + 0.37) / 32 for i in range(3, 29))
POWERS = (0.25, 0.5, 1.5)
OFFSETS = (-1 / 128, -1 / 1024, 1 / 1024, 1 / 128)
PRIMARY = 140
JUMP = 0.7


def profile(center, power):
    if not 0 < center < 1 or not math.isfinite(power) or power <= 0:
        raise ValueError("center must be in (0,1) and power must be finite and positive")
    order = power + 1
    reference = (center**order + (1 - center)**order) / order + JUMP * (1 - center)
    return lambda x: abs(x - center)**power + JUMP * (x > center), reference


def evaluate(center, power, budget, offset, method):
    f, exact = profile(center, power)
    hint = center + offset
    result = integrate(f, method, budget, hint)
    row = dict(center=center, power=power, hint=hint, offset=offset, budget=budget,
               method=method, calls=result.calls, exact=exact, estimate=result.estimate,
               error=abs(result.estimate-exact))
    return row, result


def primary_rows():
    return [evaluate(c, p, b, 0, m)[0] for b in BUDGETS for p in POWERS
            for c in CENTERS for m in METHODS]


def sensitivity_rows():
    return [evaluate(c, p, PRIMARY, offset, m)[0] for offset in OFFSETS for p in POWERS
            for c in CENTERS for m in ("aligned-uniform", "aligned-adaptive")]


def compare(baseline, candidate):
    """Paired errors keyed by (center, power). Retain exact ties."""
    if not baseline or baseline.keys() != candidate.keys():
        raise ValueError("paired results must cover identical, nonempty case sets")
    wins = sum(candidate[key] < ref for key, ref in baseline.items())
    ties = sum(candidate[key] == ref for key, ref in baseline.items())
    return dict(cases=len(baseline), wins=wins, ties=ties, losses=len(baseline)-wins-ties,
                baseline_median=median(baseline.values()), candidate_median=median(candidate.values()),
                median_paired_difference=median(candidate[k] - baseline[k] for k in candidate))


def errors(rows, method, budget=PRIMARY, power=None, offset=0):
    return {(r["center"], r["power"]): r["error"] for r in rows
            if r["method"] == method and r["budget"] == budget and r["offset"] == offset
            and (power is None or r["power"] == power)}


def summary(rows, shifted):
    aa = "aligned-adaptive"
    whole = compare(errors(rows, "uniform"), errors(rows, aa))
    families = {str(p): compare(errors(rows, "aligned-uniform", power=p),
                                errors(rows, aa, power=p)) for p in POWERS}
    criteria = {
        "at_least_80_percent_strict_wins": whole["wins"] * 5 >= whole["cases"] * 4,
        "at_least_10x_median_gain": 10 * whole["candidate_median"] <= whole["baseline_median"],
    }
    for p in POWERS[:2]:
        family = families[str(p)]
        criteria[f"at_least_2x_over_aligned_uniform_p{p}"] = (
            2 * family["candidate_median"] <= family["baseline_median"])
    curve = {str(b): {m: median(errors(rows, m, b).values()) for m in METHODS} for b in BUDGETS}
    changes = {str(offset): {m: compare(errors(rows, m), errors(shifted, m, offset=offset))
                             for m in ("aligned-uniform", aa)} for offset in OFFSETS}
    return dict(criteria=criteria, supported=all(criteria.values()), plain_comparison=whole,
                aligned_comparison_by_power=families, median_error_by_budget=curve,
                shifted_vs_exact_hint=changes)


def phase_control():
    """Place all interfaces on edges of the equal-budget uniform partition."""
    n = PRIMARY // 2
    data = [evaluate(round(c*n)/n, p, PRIMARY, 0, method)[0]
            for c in CENTERS for p in POWERS for method in METHODS]
    medians = {m: median(errors(data, m).values()) for m in METHODS}
    return dict(budget=PRIMARY, profiles=len(data)//len(METHODS), median_errors=medians,
                uniform_over_aligned_adaptive=medians['uniform']/medians['aligned-adaptive'])


def controls():
    c = 0.371
    funcs = [(f"monomial_{n}", lambda x, n=n: x**n, 1/(n+1)) for n in range(4)]
    affine, exact = profile(c, 1)
    funcs.extend([("affine_jump", affine, exact),
                  ("step_left", lambda x: float(x >= c), 1-c),
                  ("step_right", lambda x: float(x > c), 1-c),
                  ("smooth_oscillation", lambda x: math.sin(17*x), (1-math.cos(17))/17)])
    results = []
    for name, f, exact in funcs:
        for method in METHODS:
            r = integrate(f, method, PRIMARY, c)
            results.append(dict(control=name, method=method, hint=c, budget=PRIMARY, calls=r.calls,
                                exact=exact, estimate=r.estimate, error=abs(r.estimate-exact)))
    return results


def trace(result):
    def fields(panel):
        return {**asdict(panel), "priority": panel.priority, "estimate": panel.estimate}
    return dict(splits=[dict(calls_before=12+8*i, **fields(p)) for i, p in enumerate(result.splits)],
                final_active=[fields(p) for p in result.panels])


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf8") as out:
        writer = csv.DictWriter(out, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, indent=2) + "\n"


def run(out):
    rows, shifted = primary_rows(), sensitivity_rows()
    report = summary(rows, shifted)
    example, allocation = evaluate(CENTERS[9], 0.5, PRIMARY, 0, "aligned-adaptive")
    out.mkdir(exist_ok=True, parents=True)
    for filename, data in (("primary.csv", rows), ("sensitivity.csv", shifted),
                           ("controls.csv", controls())):
        write_csv(out / filename, data)
    (out / "summary.json").write_text(dump(report), encoding="utf8")
    (out / "trace.json").write_text(dump(dict(case=example, **trace(allocation))), encoding="utf8")
    print(f"Locked criteria {'passed' if report['supported'] else 'rejected'}; "
          f"{len(rows)} primary and {len(shifted)} sensitivity rows in {out}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sweep = sub.add_parser("run", help="regenerate all five experiment artifacts")
    sweep.add_argument("--out", type=Path, required=True, help="output directory")
    single = sub.add_parser("case", help="compare all four methods on one profile")
    single.add_argument("--center", type=float, required=True)
    single.add_argument("--power", type=float, required=True)
    single.add_argument("--offset", type=float, default=0)
    single.add_argument("--budget", type=int, default=PRIMARY)
    single.add_argument("--trace", action="store_true", help="include both adaptive refinement traces")
    sub.add_parser('phase-control', help='run the post-hoc grid-aligned interface comparison')
    args = parser.parse_args()
    try:
        if args.command == "phase-control":
            print(dump(phase_control()))
        elif args.command == "run":
            run(args.out)
        else:
            records = []
            for method in METHODS:
                row, result = evaluate(args.center, args.power, args.budget, args.offset, method)
                if args.trace and result.panels:
                    row.update(trace(result))
                records.append(row)
            sys.stdout.write(dump(records))
    except (ValueError, OSError) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    main()
