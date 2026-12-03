"""Choose Ewald cutoffs from an a priori truncation bound on the registered grid."""
import argparse
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, localcontext
from itertools import product
from pathlib import Path

from bounds import UP, tail_bounds
from lattice import shells
from study import B_GRID, CUTOFFS, save_csv


@dataclass(frozen=True)
class Choice:
    b: float
    R: float
    K: float
    cost: int
    real_upper: Decimal
    k_upper: Decimal
    total_upper: Decimal


def choices():
    visits = {r: sum(count for _, count in shells(r)) for r in CUTOFFS}
    for b, r, k in product(B_GRID, CUTOFFS, CUTOFFS):
        yield Choice(b, r, k, visits[r] + visits[k], *tail_bounds(b, r, k))


def describe(row):
    with localcontext(UP):
        return (f"b={row.b:g} R={row.R:g} K={row.K:g} terms={row.cost} "
            f"real≤{row.real_upper:.7E} reciprocal≤{row.k_upper:.7E} "
            f"total≤{row.total_upper:.7E} (rounded upward)")


def recommend(rows, budget, tolerance):
    pool = [r for r in rows if r.cost <= budget]
    lines = [f"Budget {budget}, truncation tolerance {tolerance}, grid size {len(rows)}."]
    if not pool:
        return "\n".join(lines + ["No configuration fits the budget."])
    best = min(pool, key=lambda r: (r.total_upper, r.cost))
    lines.append("Smallest bound within budget: " + describe(best))
    within = [r for r in pool if r.total_upper <= tolerance]
    if within:
        cheapest = min(within, key=lambda r: (r.cost, r.total_upper))
        lines.append("Least-cost configuration meeting tolerance: " + describe(cheapest))
    else:
        lines.append("No grid configuration meets the requested tolerance with this bound.")
    return "\n".join(lines)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--budget", type=int, default=300, help="maximum total vector visits")
    p.add_argument("--tolerance", default="1e-8", help="positive dimensionless |ΔM|")
    p.add_argument("--csv", type=Path, help="write all bounds at full stored precision")
    args = p.parse_args()
    try:
        tolerance = Decimal(args.tolerance)
        if not tolerance.is_finite() or tolerance <= 0 or args.budget < 0:
            p.error("provide a nonnegative budget and a finite positive tolerance")
    except InvalidOperation:
        p.error("invalid tolerance")
    rows = list(choices())
    if args.csv:
        save_csv(args.csv, [vars(r) for r in rows])
    print(recommend(rows, args.budget, tolerance))
