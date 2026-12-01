"""Single-rate right-censored Poisson model for equal-length selling periods."""
import argparse
from collections import Counter
import csv
import json
import math
from numbers import Integral
from pathlib import Path

from bounds import loss_bounds
from intervals import rate_interval
from scipy.optimize import brentq
from scipy.special import gammainc, gammaln, xlogy


def tail_bonus(cap, rate):
    """Return cap * Pr(D=cap)/Pr(D>=cap), with the rate=0 limiting value."""
    if cap == 0 or rate == 0:
        return float(cap)
    tail = gammainc(cap, rate)
    if tail > 1e-200:
        return cap * math.exp(xlogy(cap, rate) - rate - gammaln(cap + 1) - math.log(tail))
    # Factor out Pr(D=cap). In this far upper tail the ratios decrease.
    term = total = 1.0
    k = cap
    while True:
        k += 1
        term *= rate / k
        total += term
        if term * (rate / (k + 1)) <= 2e-16 * (1 - rate / (k + 1)) * total:
            break
    return cap / total


def estimate(rows, demand_ceiling=None):
    """Rows are (sales, stock). No latent demand or simulated labels are accepted."""
    exact_count = exact_sum = total_sales = periods = max_sale = 0
    ties = Counter()
    positive_sales = Counter()
    min_positive_cap = None
    for periods, (sale, cap) in enumerate(rows, start=1):
        if any(isinstance(v, bool) or not isinstance(v, Integral) for v in (sale, cap)):
            raise ValueError(f"row {periods}: sales and stock must be integer counts")
        sale, cap = int(sale), int(cap)
        if not 0 <= sale <= cap <= 1_000_000:
            raise ValueError(f"row {periods}: require 0 <= sales <= stock <= 1000000")
        if cap > 0:
            positive_sales[sale] += 1
            min_positive_cap = cap if min_positive_cap is None else min(cap, min_positive_cap)
        max_sale = max(max_sale, sale)
        total_sales += sale
        if sale == cap:
            ties[cap] += 1
        else:
            exact_count += 1
            exact_sum += sale
    if not periods:
        raise ValueError("no observations")
    positive_ties = {cap: count for cap, count in ties.items() if cap}
    result = dict(days=periods, exact_days=exact_count, zero_stock_days=ties[0],
                  positive_stock_ties=sum(positive_ties.values()), mean_sales=total_sales / periods,
                  naive_lost_per_day=0.0, poisson_rate=None, poisson_lost_per_day=None)
    result["realized_lost_bounds_per_day"] = loss_bounds(ties, periods, max_sale, demand_ceiling)
    successes = sum(n for sale, n in positive_sales.items() if sale >= min_positive_cap)
    result["poisson_rate_interval"] = rate_interval(min_positive_cap, successes, periods - ties[0])
    if exact_count == 0:
        result["status"] = "unbounded_mle" if positive_ties else "flat_likelihood"
        return result
    if not positive_ties:
        rate = exact_sum / exact_count
    else:
        def scaled_score(rate):
            bonus = sum(count * tail_bonus(cap, rate) for cap, count in positive_ties.items())
            return exact_sum - exact_count * rate + bonus

        upper = max(1.0, (exact_sum + sum(cap * n for cap, n in positive_ties.items())) / exact_count)
        # The per-capacity score bonus is at most cap.
        rate = brentq(scaled_score, 0.0, 2 * upper, xtol=1e-13)
    lost = math.fsum(n * max(0.0, rate - cap + tail_bonus(cap, rate)) for cap, n in ties.items())
    result.update(status="zero_mle" if rate == 0 else "finite", poisson_rate=float(rate),
                  poisson_lost_per_day=lost / periods)
    return result


def read_rows(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file, strict=True)
        if reader.fieldnames is None or len(reader.fieldnames) != len(set(reader.fieldnames)):
            raise ValueError("CSV needs unique field names")
        if not {"sales", "stock"}.issubset(reader.fieldnames):
            raise ValueError("CSV needs sales and stock fields")
        for row in reader:
            if None in row or any(v is None for v in row.values()):
                raise ValueError(f"CSV line {reader.line_num}: unexpected column count")
            try:
                yield int(row["sales"]), int(row["stock"])
            except ValueError as exc:
                raise ValueError(f"CSV line {reader.line_num}: expected integer sales and stock") from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    fit = commands.add_parser("fit", help="estimate mean demand and realized-window loss from a CSV")
    fit.add_argument("csv", type=Path)
    fit.add_argument("--demand-ceiling", type=int, help="hard upper bound on each daily latent demand; for bounds only")
    study = commands.add_parser("study", help="reproduce primary and stress experiments")
    study.add_argument("output", type=Path, help="new or empty results directory")
    study.add_argument("--seed", default=473916, type=int)
    study.add_argument("--days", default=240, type=int)
    study.add_argument("--repeats", default=160, type=int)
    args = parser.parse_args()
    try:
        if args.command == "fit":
            result = estimate(read_rows(args.csv), args.demand_ceiling)
        else:
            from study import run
            result = run(args.output, args.seed, args.days, args.repeats)
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    except (ValueError, OSError, csv.Error) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    main()
