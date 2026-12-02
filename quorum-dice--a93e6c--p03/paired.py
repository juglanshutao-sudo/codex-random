"""Compare two evidence statistics on the same prespecified inspection dates."""
from argparse import ArgumentParser
from bisect import bisect_right
import csv
from fractions import Fraction
from math import comb
import sys

from quorum import Design, choose, first_hits, metrics, read_fraction, weights

COLUMNS = ("schedule", "N", "K1", "true_K", "risk_budget", "statistic", "cutoff_mode",
           "score_cutoff", "max_null_risk", "early_confirm", "mean_draws",
           "next_cutoff", "next_boundary_risk")


def dates(spec, n):
    if spec == "every":
        return tuple(range(1, n))
    try:
        values = tuple(int(part) for part in spec.split(","))
    except ValueError as exc:
        raise ValueError("looks must be 'every' or increasing comma-separated integers") from exc
    if not values or values != tuple(sorted(set(values))) or not all(0 < t < n for t in values):
        raise ValueError("look dates must be distinct, strictly increasing and in 1..N-1")
    return values


def scores(d, looks, statistic):
    """Scores <= cutoff confirm. Omit states impossible on the low-blue side."""
    values = {}
    for t in looks:
        null = weights(d.n, d.n // 2, t)
        alt = weights(d.n, d.alt, t)
        tail = 0
        for s in range(t, -1, -1):
            tail += null[s]
            if statistic == "tail":
                score = Fraction(tail, comb(d.n, t))
            elif s > d.n // 2:
                score = Fraction(0)
            elif null[s] and alt[s]:
                score = Fraction(null[s], alt[s])
            else:
                continue
            if score <= 1:
                values[t, s] = score
    return values


def boundary_risk(n, region):
    """Backward count of orders ever crossing, independently of forward first_hits."""
    k = n // 2
    later = [0] * (n + 1)
    for t in range(n - 1, -1, -1):
        earlier = [0] * (t + 1)
        for s in range(max(0, k - n + t), min(k, t) + 1):
            if (t, s) in region:
                earlier[s] = choose(n - t, k - s)
            else:
                earlier[s] = later[s] + later[s + 1]
        later = earlier
    return Fraction(later[0], comb(n, k))


def compare(d, k, looks, label):
    for statistic in ("tail", "inverse_lr"):
        score = scores(d, looks, statistic)
        grid = sorted({Fraction(0), Fraction(1), *score.values()})
        def region(cutoff):
            return {state for state, value in score.items() if value <= cutoff}

        def risk(cutoff):
            return boundary_risk(d.n, region(cutoff))

        # Nested acceptance regions give a nondecreasing crossing probability.
        above = bisect_right(grid, d.alpha, key=risk)
        modes = (("nominal", d.alpha), ("calibrated", grid[above - 1]))
        for mode, cutoff in modes:
            counts = first_hits(d.n, region(cutoff))
            max_risk = max(metrics(row)[0] for row in counts[:d.n // 2 + 1])
            if max_risk != risk(cutoff):
                raise ArithmeticError("Worst composite null risk did not match backward count")
            early, work = metrics(counts[k])
            next_cut = grid[above] if above < len(grid) and mode == "calibrated" else None
            yield dict(zip(COLUMNS, (label, d.n, d.alt, k, d.alpha, statistic, mode, cutoff,
                                     max_risk, early, work, next_cut,
                                     risk(next_cut) if next_cut is not None else None)))


def sweep():
    d = Design(24, 16, Fraction(1, 20), 1, 12)
    schedules = [str(t) for t in range(1, 24)] + ["8,16", "6,12,18", "3,10,15,22", "every"]
    for schedule in schedules:
        yield from compare(d, 16, dates(schedule, d.n), schedule)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--n", type=int, default=24)
    parser.add_argument("--alt", type=int)
    parser.add_argument("--blue", type=int)
    parser.add_argument("--alpha", type=read_fraction, default=Fraction(1, 20))
    parser.add_argument("--looks", default="12", help="e.g. 12, 6,12,18 or every")
    parser.add_argument("--sweep", action="store_true", help="emit the published N=24 sweep as CSV")
    args = parser.parse_args()
    if args.sweep:
        if len(sys.argv) != 2:
            parser.error("--sweep uses the published settings; run it by itself")
        writer = csv.DictWriter(sys.stdout, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(sweep())
        return
    try:
        d = Design(args.n, args.alt if args.alt is not None else (2 * args.n + 2) // 3,
                   args.alpha, 1, args.n // 2)
        k = d.alt if args.blue is None else args.blue
        if not 0 <= k <= d.n:
            raise ValueError("true blue count must be in 0..N")
        looks = dates(args.looks, d.n)
    except ValueError as exc:
        parser.error(str(exc))
    print(f"N={d.n}; K1={d.alt}; true K={k}; risk budget={d.alpha}; looks={looks}")
    print("statistic    cutoff mode   score cutoff     worst null   early confirm   mean draws")
    for row in compare(d, k, looks, args.looks):
        print(f"{row['statistic']:12} {row['cutoff_mode']:12} {str(row['score_cutoff']):14} "
              f"{float(row['max_null_risk']):10.4%} {float(row['early_confirm']):14.4%} "
              f"{float(row['mean_draws']):12.4f}")


if __name__ == "__main__":
    main()
