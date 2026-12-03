"""Exact conditional McNemar experiments. All decision comparisons are rational."""
import argparse
from decimal import Decimal
from functools import lru_cache
from fractions import Fraction as F
import json
from math import comb

METHODS = ("exact", "mid")


@lru_cache(maxsize=256)
def null_rows(d):
    """Two-sided inclusive tail and doubled mid-tail by gain count."""
    den = 2**d
    before = 0
    half = []
    for k in range(d // 2 + 1):
        mass = comb(d, k)
        half.append((F(min(den, 2 * (before + mass)), den), F(2 * before + mass, den)))
        before += mass
    return tuple(half[min(b, d-b)] for b in range(d+1))


def rational_text(value):
    """Render exact integers even beyond Python's int-to-decimal digit limit."""
    numerator = str(Decimal(value.numerator))
    if value.denominator == 1:
        return numerator
    return numerator + "/" + str(Decimal(value.denominator))


def table(cells, alpha):
    a, b, c, e = cells
    d = b+c
    p = null_rows(d)[b]
    return {"table": [[a, b], [c, e]], "n": sum(cells), "before_ones": c+e,
            "after_ones": b+e, "d": d, "net": b-c, "direction_information": d > 0,
            "alpha": rational_text(alpha), **{method: {"p": float(v), "fraction": rational_text(v),
            "reject": v <= alpha} for method, v in zip(METHODS, p)}}


@lru_cache(maxsize=2048)
def acceptance(d, alpha, method_index):
    # Symmetry and monotonicity give a contiguous non-rejection region.
    accepted = [b for b, p in enumerate(null_rows(d)) if p[method_index] > alpha]
    return (accepted[0], accepted[-1]) if accepted else ()


def conditional_rates(d, alpha, q):
    weights = [comb(d, b) * q.numerator**b * (q.denominator-q.numerator)**(d-b)
               for b in range(d+1)]
    results = []
    for index in range(len(METHODS)):
        interval = acceptance(d, alpha, index)
        rate = F(1)
        if interval:
            lo, hi = interval
            rate = F(sum(weights[:lo]) + sum(weights[hi+1:]), q.denominator**d)
        results.append((interval, rate))
    return results


def rates(d, alpha, q):
    row = {"d": d, "alpha": rational_text(alpha), "q": rational_text(q)}
    for method, (interval, rate) in zip(METHODS, conditional_rates(d, alpha, q)):
        row[method] = {"accept_b": list(interval), "rate": float(rate), "fraction": rational_text(rate)}
    return row


def mixture(n, alpha, rho, q):
    """Average the existing rules over iid discordance indicators."""
    totals = [F(0), F(0)]
    for d in range(n+1):
        weight = comb(n,d) * rho**d * (1-rho)**(n-d)
        if weight:
            for index, (_, rate) in enumerate(conditional_rates(d, alpha, q)):
                totals[index] += weight * rate
    fixed = conditional_rates(n, alpha, q)
    result = {"n": n, "alpha": rational_text(alpha), "rho": rational_text(rho),
              "q": rational_text(q), "estimand": "size" if q == F(1,2) else "power"}
    for index, method in enumerate(METHODS):
        conditional = fixed[index][1]
        result[method] = {"mixture_rate": float(totals[index]),
                          "mixture_fraction": rational_text(totals[index]),
                          "fixed_d_equals_n_rate": float(conditional),
                          "fixed_d_equals_n_fraction": rational_text(conditional)}
    return result


def margins(n, before, after, alpha):
    for both in range(min(before, after), max(0, before+after-n)-1, -1):
        yield table((n-before-after+both, after-both, before-both, both), alpha)


def witnesses(limit, alpha):
    found = {}
    reviewed = 0
    for n in range(1, limit+1):
        for before in range(n+1):
            for after in range(before+1, n+1):
                reviewed += 1
                previous = None
                for row in margins(n, before, after, alpha):
                    if previous:
                        for method in METHODS:
                            if method not in found and previous[method]["reject"] != row[method]["reject"]:
                                found[method] = {"minimum_n": n, "tables": [previous, row]}
                    previous = row
        if len(found) == len(METHODS):
            break
    return {"alpha": rational_text(alpha), "max_n_requested": limit, "exhausted_through_n": n,
            "positive_net_margin_groups_checked": reviewed, "witnesses": found}


def probability(value):
    try:
        p = F(value)
    except (ValueError, ZeroDivisionError) as exc:
        raise argparse.ArgumentTypeError("expected a decimal or fraction") from exc
    if not 0 <= p <= 1:
        raise argparse.ArgumentTypeError("probability must lie in [0,1]")
    return p


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="cmd", required=True)
    one = subs.add_parser("table", help="rows before 0/1, columns after 0/1")
    one.add_argument("cells", metavar="CELL", type=int, nargs=4)
    scan = subs.add_parser("sweep", help="conditional rejection probabilities in JSON Lines")
    scan.add_argument("--d-min", type=int, default=0)
    scan.add_argument("--d-max", type=int, default=60)
    scan.add_argument("--q", type=probability, nargs="+", default=list(map(F, [".2",".35",".5",".65",".8"])))
    family = subs.add_parser("margins", help="enumerate every feasible pairing for fixed margins")
    for name in ("n", "before", "after"):
        family.add_argument(name, type=int)
    search = subs.add_parser("witness", help="smallest same-margin decision switch by method")
    search.add_argument("--max-n", type=int, default=20)
    mix = subs.add_parser("mixture", help="average rejection over D ~ Bin(n,rho)")
    mix.add_argument("n", type=int)
    mix.add_argument("--rho", type=probability, nargs="+", required=True)
    mix.add_argument("--q", type=probability, nargs="+", default=[F(1,2)])
    for command in (one, scan, family, search, mix):
        command.add_argument("--alpha", type=probability, default=F("0.05"))
    args = parser.parse_args()
    if not 0 < args.alpha < 1:
        parser.error("alpha must lie strictly between zero and one")
    if args.cmd == "table":
        if min(args.cells) < 0 or sum(args.cells) == 0 or sum(args.cells[1:3]) > 512:
            parser.error("use nonnegative counts, at least one pair, and at most 512 discordances")
        rows = [table(args.cells, args.alpha)]
    elif args.cmd == "margins":
        if not 1 <= args.n <= 512 or not (0 <= args.before <= args.n and 0 <= args.after <= args.n):
            parser.error("require 1 <= n <= 512, both margins between 0 and n")
        rows = margins(args.n, args.before, args.after, args.alpha)
    elif args.cmd == "sweep":
        if not 0 <= args.d_min <= args.d_max <= 256:
            parser.error("require 0 <= d-min <= d-max <= 256")
        rows = (rates(d, args.alpha, q) for d in range(args.d_min, args.d_max+1) for q in args.q)
    elif args.cmd == "mixture":
        if not 1 <= args.n <= 128:
            parser.error("require 1 <= n <= 128 for mixture")
        rows = (mixture(args.n, args.alpha, rho, q) for rho in args.rho for q in args.q)
    else:
        if not 1 <= args.max_n <= 40:
            parser.error("require 1 <= max-n <= 40")
        rows = [witnesses(args.max_n, args.alpha)]
    for row in rows:
        print(json.dumps(row, separators=(",", ":")))


if __name__ == "__main__":
    main()
