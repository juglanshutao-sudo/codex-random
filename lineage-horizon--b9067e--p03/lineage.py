"""Finite-horizon Galton–Watson comparisons; requires Python 3.10+ only."""
import argparse
from decimal import Decimal as D, localcontext
from fractions import Fraction as F
import json
from pathlib import Path
import re
import sys

ZERO, ONE = D(0), D(1)
PRECISION = 64
MAX_GENERATION = 2000
MAX_FOUNDERS = 64
MAX_STATE = 128


def bounded(value, low, high, label):
    if not low <= value <= high:
        raise ValueError(f"{label} must be in {low}..{high}")
    return value


def read_laws(path):
    with Path(path).open(encoding="utf-8") as source:
        data = json.load(source, parse_float=str)
    if not isinstance(data, dict) or not isinstance(data.get("laws"), list):
        raise ValueError("provide an object with a laws array")
    bounded(len(data["laws"]), 1, 8, "number of laws")
    laws = {}
    for law in data["laws"]:
        if not isinstance(law, dict):
            raise ValueError("each law needs name and probabilities")
        name, values = law.get("name"), law.get("probabilities")
        if (not isinstance(name, str) or not name.strip() or len(name) > 40
                or not name.isprintable() or name in laws):
            raise ValueError("names must be unique printable strings of 1..40 characters")
        if not isinstance(values, list):
            raise ValueError(f"{name}: probabilities must be an array indexed from zero")
        bounded(len(values), 1, 33, "number of probability entries")
        if any(not re.fullmatch(r"(?:0|1)(?:\.[0-9]{1,12})?", str(v)) for v in values):
            raise ValueError(f"{name}: use nonnegative plain decimals with up to 12 places")
        p = [F(str(v)) for v in values]
        if sum(p) != 1:
            raise ValueError(f"{name}: probabilities must sum to exactly 1, got {sum(p)}")
        while not p[-1]:
            p.pop()
        laws[name] = p
    return laws


def mean(p):
    return sum(k * mass for k, mass in enumerate(p))


def decimal(value):
    return D(value.numerator) / D(value.denominator)


def polynomial(coefficients, x):
    result = coefficients[-1]
    for c in reversed(coefficients[:-1]):
        result = result * x + c
    return result


def least_root(p):
    if not p[0]:
        return ZERO, "zero_unreachable"
    if mean(p) <= 1:
        return ONE, "certain_extinction"
    # G(s)-s = (1-s) [1 - Σ_{j=0}^{K-1} s^j P(X>j)].
    # The bracket decreases from p0 to 1-mean. All signs below are exact.
    tail = F(0)
    coeff = []
    for pk in reversed(p[1:]):
        tail += pk
        coeff.append(-tail)
    coeff.reverse()
    coeff[0] += 1
    left, right = F(0), F(1)
    for _ in range(230):
        mid = (left + right) / 2
        sign = polynomial(coeff, mid)
        if not sign:
            return decimal(mid), "interior_root"
        if sign > 0:
            left = mid
        else:
            right = mid
    return decimal((left + right) / 2), "interior_root"


def divided(coeff, x, y):
    """(G(x)-G(y))/(x-y), also valid at equality."""
    result, at_y = ZERO, coeff[-1]
    for c in reversed(coeff[:-1]):
        result, at_y = result * x + at_y, at_y * y + c
    return result


def power_difference_factor(x, y, n):
    """Divided difference of u**n by binary splitting."""
    if n == 1:
        return ONE
    half = n // 2
    factor = power_difference_factor(x, y, half) * (x**half + y**half)
    if n % 2:
        return x * factor + y**(n - 1)
    return factor


def trajectory(p, founders, horizon):
    bounded(founders, 1, MAX_FOUNDERS, "founders")
    bounded(horizon, 0, MAX_GENERATION, "generations")
    with localcontext() as ctx:
        ctx.prec = PRECISION
        # Bounds accommodate even 64 simultaneous rare lineages and horizons of 2000.
        ctx.Emin, ctx.Emax = -99999999, 99999999
        limit, regime = least_root(p)
        coeff = [decimal(pk) for pk in p]
        m = decimal(mean(p))
        q, prev = ZERO, ZERO
        remaining, increment, expectation = limit, ZERO, D(founders)
        eventual = limit**founders
        rows = []
        for t in range(horizon + 1):
            rows.append(dict(t=t, by=q**founders,
                             new=increment * power_difference_factor(q, prev, founders),
                             later=remaining * power_difference_factor(limit, q, founders),
                             never=ONE-eventual, expected=expectation))
            if t == horizon:
                break
            next_increment = coeff[0] if t == 0 else increment * divided(coeff, q, prev)
            remaining *= divided(coeff, limit, q)
            prev, q = q, polynomial(coeff, q)
            increment = next_increment
            expectation *= m
    return regime, eventual, rows


def exact_distribution(p, founders, generation):
    """Mix the transition law of sums of i iid individuals, using exact fractions."""
    bounded(founders, 1, MAX_FOUNDERS, "founders")
    bounded(generation, 0, 8, "full-distribution generation")
    if founders * (len(p)-1)**generation > MAX_STATE:
        raise ValueError(f"full support exceeds {MAX_STATE}; reduce founders or generation")
    current = {founders: F(1)}
    offspring = [(i, pk) for i, pk in enumerate(p) if pk]
    for _ in range(generation):
        mixture = {}
        conditional = {0: F(1)}
        for size in range(max(current) + 1):
            if size in current:
                for count, prob in conditional.items():
                    mixture[count] = mixture.get(count, F(0)) + current[size] * prob
            if size == max(current):
                break
            nxt = {}
            for count, prob in conditional.items():
                for i, pk in offspring:
                    nxt[count+i] = nxt.get(count+i, F(0)) + prob * pk
            conditional = nxt
        current = mixture
    return dict(sorted(current.items()))


def fraction_text(value):
    """Encode exact bounded PMF fractions, including integers over 4300 digits."""
    # Constructing Decimal from an integer is exact at every context precision.
    numerator = format(D(value.numerator), "f")
    if value.denominator == 1:
        return numerator
    return numerator + "/" + format(D(value.denominator), "f")


def number(x):
    return "0" if not x else format(x, ".18g")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    compare = commands.add_parser("compare", help="per-generation horizon comparison")
    compare.add_argument("--generations", type=int, default=10)
    compare.add_argument("--format", choices=["table", "json"], default="table")
    dist = commands.add_parser("distribution", help="full short-term PMF as exact fractions")
    dist.add_argument("--generation", type=int, default=2)
    for sub in (compare, dist):
        sub.add_argument("input", help="JSON file of named offspring arrays")
        sub.add_argument("--founders", type=int, default=1)
    args = parser.parse_args()
    try:
        laws = read_laws(args.input)
        if args.command == "distribution":
            result = {name: {k: fraction_text(v) for k, v in
                             exact_distribution(p, args.founders, args.generation).items()}
                      for name, p in laws.items()}
            print(json.dumps(dict(founders=args.founders, generation=args.generation,
                                  distributions=result), ensure_ascii=False, indent=2))
            return
        result = {}
        for name, p in laws.items():
            regime, eventual, rows = trajectory(p, args.founders, args.generations)
            result[name] = dict(mean=str(mean(p)), eventual=number(eventual), regime=regime,
                                rows=[{k: v if k == "t" else number(v) for k,v in r.items()}
                                      for r in rows])
        if args.format == "json":
            print(json.dumps(dict(founders=args.founders, laws=result), ensure_ascii=False, indent=2))
        else:
            print(f"Founders = {args.founders}")
            for name, r in result.items():
                print(f"{name}   mean {r['mean']}   eventual extinction {r['eventual']}")
            print("t\t" + "\t".join(f"{name}.{key}" for name in result
                                      for key in ("by", "new", "later", "expected")))
            for t in range(args.generations + 1):
                print(str(t) + "\t" + "\t".join(format(D(r["rows"][t][key]), ".7g") for r in
                      result.values() for key in ("by", "new", "later", "expected")))
    except (OSError, ValueError) as err:
        parser.exit(2, f"input error: {err}\n")


if __name__ == "__main__":
    main()
