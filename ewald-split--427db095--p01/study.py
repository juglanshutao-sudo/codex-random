"""Replay the registered finite grid; write all observations and a short summary."""
import argparse
import csv
from dataclasses import asdict
from itertools import product
from pathlib import Path

from ewald import evaluate

B_GRID = (.6, .8, 1., 1.2, 1.4, 1.6, 1.8, 2., 2.4)
CUTOFFS = (1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5, 6)


def save_csv(path, records):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def show(row):
    return (f"b={row.b:g} R={row.R:g} K={row.K:g} terms={row.cost} "
            f"|ΔM|={row.absolute_error:.3e} "
            f"δr={row.delta_M_real:+.3e} δk={row.delta_M_k:+.3e} "
            f"|δr|+|δk|={row.sum_absolute_tails:.3e}")


def study(out):
    out.mkdir(parents=True, exist_ok=True)
    rows = [evaluate(2, b, r, k) for b, r, k in product(B_GRID, CUTOFFS, CUTOFFS)]
    save_csv(out / "grid.csv", [asdict(row) for row in rows])
    trials = []
    for b in (.5, .6, 1.3, 2.4, 3):
        for radius in (12, 18, 20):
            trials.append(("control", evaluate(2, b, radius, radius)))
    for cutoff in CUTOFFS:
        trials.append(("R_fixed", evaluate(2, 1.3, 1, cutoff)))
        trials.append(("K_fixed", evaluate(2, 1.3, cutoff, 1)))
    for length in (2, 4):
        trials.append(("scale", evaluate(length, 1.3, 3, 3)))
    save_csv(out / "checks.csv", [dict(series=s, **asdict(row)) for s, row in trials])

    lines = [f"Configurations = {len(rows)}   d=L/2   reference M=1.7475645946331821906"]
    for budget in (100, 300, 1000):
        pool = [row for row in rows if row.cost <= budget]
        by_tails = lambda row: (row.sum_absolute_tails, row.cost)
        baseline = min((p for p in pool if p.b == 1 and p.R == p.K), key=by_tails)
        equal = min((p for p in pool if p.R == p.K), key=by_tails)
        fixed = min((p for p in pool if p.b == 1), key=by_tails)
        best = min(pool, key=by_tails)
        by_total = min(pool, key=lambda row: (row.absolute_error, row.cost))
        lines += [f"\nBudget ≤ {budget} ({len(pool)} legal configurations)",
                  "  equal-radius baseline  " + show(baseline),
                  "  b free, equal radii    " + show(equal),
                  "  b fixed, radii free    " + show(fixed),
                  "  min sum of tails       " + show(best),
                  "  min external error     " + show(by_total)]
    # Avoid claiming a cancellation ratio dominated by double rounding noise.
    resolved = [row for row in rows if row.absolute_error > 1e-12]
    cancelled = max(resolved, key=lambda row: row.sum_absolute_tails / row.absolute_error)
    lines += ["\nPost-hoc resolved subset (external error > 1e-12): cancellation witness  " + show(cancelled),
              f"  shrinkage factor = {cancelled.sum_absolute_tails / cancelled.absolute_error:.2f}",
              "\nOne-sided limits at b=1.3"]
    lines.extend("  " + show(r) for s, r in trials if s in ("R_fixed", "K_fixed") and
                 max(r.R, r.K) in (3, 6))
    report = "\n".join(lines) + "\n"
    (out / "summary.txt").write_text(report, encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="output folder for CSVs and summary")
    print(study(parser.parse_args().directory), end="")
