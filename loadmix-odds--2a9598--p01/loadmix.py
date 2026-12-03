"""Command-line entry point. Core study uses only the Python standard library."""
import argparse
import csv
from dataclasses import asdict, replace
from decimal import Decimal
from fractions import Fraction as F
import json
from pathlib import Path

from envelope import envelope
from model import Case, analyze, exact_experiment, simulate

WITNESS = Path(__file__).resolve().parent / "examples" / "reversal.json"
SEEDS = [173, 3121, 7001]
SIZES = [16, 48, 128]
DIRECTIONS = ["lower", "tie", "higher"]


def fraction_text(value):
    if not isinstance(value, F):
        raise TypeError(f"unsupported JSON value: {type(value).__name__}")
    # Model-generated integers can exceed CPython's decimal string conversion limit.
    # Decimal(int) preserves every digit; the JSON input parser keeps its own limit.
    numerator = str(Decimal(value.numerator))
    if value.denominator == 1:
        return numerator
    return numerator + "/" + str(Decimal(value.denominator))


def json_text(obj):
    return json.dumps(obj, default=fraction_text, ensure_ascii=False, indent=2) + "\n"


def table(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def case_file(path):
    with path.open(encoding="utf-8") as f:
        return Case.read(json.load(f))


def study(out, runs):
    if not 1 <= runs <= 100000:
        raise ValueError("simulation repetitions per seed must be between 1 and 100000")
    c = case_file(WITNESS)
    designs = {"reversal": c, "balanced": replace(c, old_mix=F(1,2), new_mix=F(1,2)),
               "near_boundary": replace(c, new_mix=F(5,8))}
    grid = []
    for i in range(21):
        for j in range(21):
            x = replace(c, old_mix=F(i,20), new_mix=F(j,20))
            result = analyze(x)
            old, new = result["risks"]["crude"]
            grid.append({"old_mix": x.old_mix, "new_mix": x.new_mix, "crude_diff": new - old,
                         "crude_or": result["odds_ratios"]["crude"],
                         "tie_at": result["boundary"]["root"]})
    exact_rows, mc_rows = [], []
    for name, x in designs.items():
        for n in SIZES:
            exact = exact_experiment(x, n)["probabilities"]
            for method, probs in exact.items():
                for direction in DIRECTIONS:
                    p = probs[direction]
                    exact_rows.append({"design": name, "n_per_version": n, "method": method,
                                       "direction": direction, "exact": p, "decimal": float(p)})
            for seed in SEEDS:
                draws = simulate(x, n, runs, seed)
                for method, bins in draws.items():
                    for direction, count in zip(DIRECTIONS, bins):
                        mc_rows.append({"design": name, "n_per_version": n, "method": method,
                                        "direction": direction, "seed": seed, "runs": runs, "count": count})
    out.mkdir(exist_ok=True, parents=True)
    table(out / "phase.csv", grid)
    table(out / "exact.csv", exact_rows)
    table(out / "simulation.csv", mc_rows)
    manifest = {"designs": {k: asdict(v) for k, v in designs.items()}, "seeds": SEEDS,
                "n_per_version": SIZES, "runs_per_seed": runs,
                "witness": analyze(c), "phase_grid_step": "1/20"}
    (out / "study.json").write_text(json_text(manifest), encoding="utf-8")
    print(f"{len(grid)} phase cells, {len(exact_rows)} exact probabilities, {len(mc_rows)} seeded counts")


def main():
    parser = argparse.ArgumentParser(description="Two-load failure odds and exact reversal certificates")
    sub = parser.add_subparsers(dest="action", required=True)
    case = sub.add_parser("inspect", help="inspect a population or sample design")
    case.add_argument("case", type=Path, nargs="?", default=WITNESS)
    case.add_argument("--n", type=int, help="fixed sample size per version")
    region = sub.add_parser("envelope", help="sharp crude risk-difference bounds over mix ranges")
    region.add_argument("case", type=Path, nargs="?", default=WITNESS)
    region.add_argument("--old-range", nargs=2, default=["0","1"], metavar=("LO","HI"))
    region.add_argument("--new-range", nargs=2, default=["0","1"], metavar=("LO","HI"))
    run = sub.add_parser("study", help="reproduce registered population and sample experiments")
    run.add_argument("output", type=Path)
    run.add_argument("--runs", type=int, default=2000, help="simulation replicates per seed and design")
    args = parser.parse_args()
    try:
        if args.action == "study":
            study(args.output, args.runs)
        elif args.action == "envelope":
            print(json_text(envelope(case_file(args.case), args.old_range, args.new_range)), end="")
        else:
            c = case_file(args.case)
            result = {"case": asdict(c), **analyze(c)}
            if args.n is not None:
                result["sampling"] = exact_experiment(c, args.n)
            print(json_text(result), end="")
    except (OSError, ValueError, ZeroDivisionError) as exc:
        parser.exit(2, f"loadmix: {exc}\n")


if __name__ == "__main__":
    main()
