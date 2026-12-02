"""Run one diagnostic or regenerate the registered Stencil Wind experiment."""
import argparse
import csv
import json
from itertools import product
from pathlib import Path
from statistics import median

from transport import Case, exact, solve

METHODS = ("upwind", "minmod")
SHAPES = ("sine", "hat")
CELLS = (64, 128, 256, 512)
CFLS = (0.2, 0.5, 0.8, 1.0)
PHASES = (0.0, 0.25, 0.5)
SPEEDS = (-1.0, 1.0)


def write_table(path, rows):
    with path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def pair(case):
    solutions, rows = {}, []
    for method in METHODS:
        solutions[method], metrics = solve(case, method)
        rows.append(metrics)
    return solutions, rows


def comparison(case, metrics):
    baseline, limited = (row["l1"] for row in metrics)
    ratio = limited / baseline if baseline > 0 else None
    return dict(vars(case), upwind_l1=baseline, minmod_l1=limited,
                ratio=ratio, win=baseline > 0 and limited <= .75 * baseline)


def profile(case, solutions):
    reference = exact(case, case.time)
    return [dict(shape=case.shape, cell=i, x=(i + 0.5) / case.cells,
                 exact=reference[i], upwind=solutions["upwind"][i],
                 minmod=solutions["minmod"][i]) for i in range(case.cells)]


def single(args):
    case = Case(args.shape, args.cells, args.cfl, args.speed, args.phase, args.time)
    solutions, rows = pair(case)
    args.out.mkdir(parents=True, exist_ok=True)
    write_table(args.out / "profile.csv", profile(case, solutions))
    write_table(args.out / "metrics.csv", rows)
    write_table(args.out / "comparison.csv", [comparison(case, rows)])
    print(json.dumps(rows, indent=2))


def verdict(rows, pairs):
    result = {}
    for shape in SHAPES:
        subset = [row for row in pairs if row["shape"] == shape and row["cfl"] < 1]
        wins = sum(row["win"] for row in subset)
        ratios = [r["ratio"] for r in subset if r["ratio"] is not None]
        result[shape] = dict(wins=wins, pairs=len(subset), median_ratio=median(ratios) if ratios else None,
                             worst_ratio=max(ratios, default=None), passes=wins / len(subset) >= 0.90)
    maxima = {key: max(row[key] for row in rows)
              for key in ("mass_drift", "bounds_excess", "tv_step_rise")}
    control = [row for row in rows if row["cfl"] == 1.0]
    control_error = max(row["linf"] for row in control)
    result.update(trajectories=len(rows), invariant_maxima=maxima, controls=len(control),
                  control_linf=control_error,
                  supported=all(result[s]["passes"] for s in SHAPES)
                  and max(maxima.values()) <= 1e-11 and control_error <= 1e-12)
    return result


def benchmark(args):
    args.out.mkdir(parents=True, exist_ok=True)
    rows, pairs, profiles = [], [], []
    for shape, n, c, a, phase in product(SHAPES, CELLS, CFLS, SPEEDS, PHASES):
        case = Case(shape, n, c, a, phase)
        solutions, metrics = pair(case)
        rows.extend(metrics)
        pairs.append(comparison(case, metrics))
        if n == 128 and c == .5 and a == 1 and phase == .5:
            profiles.extend(profile(case, solutions))
    result = verdict(rows, pairs)
    write_table(args.out / "cases.csv", rows)
    write_table(args.out / "pairs.csv", pairs)
    write_table(args.out / "profiles.csv", profiles)
    report = json.dumps(result, indent=2, allow_nan=False)
    (args.out / "summary.json").write_text(report + "\n", encoding="utf-8")
    print(report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="command", required=True)
    single_parser = cmds.add_parser("run", help="solve both schemes and export all cells")
    single_parser.add_argument("--shape", choices=SHAPES, default="hat")
    single_parser.add_argument("--cells", type=int, default=128)
    single_parser.add_argument("--cfl", type=float, default=.5)
    single_parser.add_argument("--speed", type=float, default=1)
    single_parser.add_argument("--phase", type=float, default=.5, help="offset in cells")
    single_parser.add_argument("--time", type=float, default=.375)
    single_parser.add_argument("--out", type=Path, required=True)
    single_parser.set_defaults(func=single)
    sweep = cmds.add_parser("benchmark", help="run the full registered matrix")
    sweep.add_argument("--out", type=Path, required=True)
    sweep.set_defaults(func=benchmark)
    args = parser.parse_args()
    try:
        args.func(args)
    except (ValueError, OSError, OverflowError) as error:
        parser.exit(2, f"wind: {error}\n")


if __name__ == "__main__":
    main()
