"""Exact first-hit distributions for uniform binary orders in a finite urn."""
from argparse import ArgumentParser, ArgumentTypeError
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction
from math import comb

METHODS = ("fixed", "peek", "lr")


def choose(n, k):
    return comb(n, k) if 0 <= k <= n else 0


@dataclass(frozen=True)
class Design:
    n: int
    alt: int
    alpha: Fraction
    step: int
    look: int

    def __post_init__(self):
        if not 2 <= self.n <= 100:
            raise ValueError("N must be between 2 and 100")
        if not self.n // 2 < self.alt <= self.n:
            raise ValueError("K1 must be a strict blue majority no larger than N")
        if not 0 < self.alpha < 1:
            raise ValueError("alpha must be strictly between zero and one")
        if not 1 <= self.step <= self.n or not 1 <= self.look < self.n:
            raise ValueError("step must be in 1..N and look in 1..N-1")


def weights(n, k, t):
    return [choose(k, s) * choose(n - k, t - s) for s in range(t + 1)]


def boundary(d, method):
    """Set of all pre-census (draws, blue count) at which the rule confirms."""
    if method not in METHODS:
        raise ValueError(f"Unknown method {method}")
    looks = (d.look,) if method == "fixed" else range(d.step, d.n, d.step)
    region = set()
    for t in looks:
        null = weights(d.n, d.n // 2, t)
        alt = weights(d.n, d.alt, t) if method == "lr" else None
        total = comb(d.n, t)
        tail = 0
        for s in range(t, -1, -1):
            tail += null[s]
            if method == "lr":
                certain = s > d.n // 2
                hit = certain or (null[s] > 0 and
                                  alt[s] * d.alpha.numerator >= null[s] * d.alpha.denominator)
            else:
                hit = tail * d.alpha.denominator <= total * d.alpha.numerator
            if hit:
                region.add((t, s))
    return region


def distributions(d, method):
    """For every K, count complete orders by the number of tickets read."""
    return first_hits(d.n, boundary(d, method))


def first_hits(n, region):
    """Count complete orders given a fixed set of pre-census stopping states."""
    by_k = [[0] * (n + 1) for _ in range(n + 1)]
    live = Counter({0: 1})
    for t in range(1, n + 1):
        branches = Counter()
        for s, prefixes in live.items():
            branches[s] += prefixes
            branches[s + 1] += prefixes
        live = Counter()
        for s, prefixes in branches.items():
            if t == n or (t, s) in region:
                for remaining_blue in range(n - t + 1):
                    by_k[s + remaining_blue][t] += prefixes * comb(n - t, remaining_blue)
            else:
                live[s] = prefixes
    if any(sum(row) != comb(n, k) for k, row in enumerate(by_k)):
        raise ArithmeticError("First-hit counts do not partition all orders")
    return tuple(tuple(row) for row in by_k)


def metrics(counts):
    total = sum(counts)
    early = Fraction(total - counts[-1], total)
    mean = Fraction(sum(t * count for t, count in enumerate(counts)), total)
    return early, mean


def trace(d, sequence):
    if len(sequence) != d.n or set(sequence) - {"B", "Y"}:
        raise ValueError("sequence must contain exactly N letters, B or Y")
    regions = {m: boundary(d, m) for m in METHODS}
    stopped = {}
    s = 0
    print("draw  ticket  blue  first decision")
    for t, ticket in enumerate(sequence, start=1):
        s += ticket == "B"
        first = [m for m in METHODS if m not in stopped and (t, s) in regions[m]]
        for m in first:
            stopped[m] = t
        print(f"{t:4}  {ticket:6}  {s:4}  {', '.join(first) or '·'}")
    outcome = "blue majority" if s > d.n // 2 else "no blue majority"
    print(f"Full order contains {s}/{d.n} blue: {outcome}.")
    for m in METHODS:
        label = f"confirmed at draw {stopped[m]}" if m in stopped else f"census: {outcome}"
        print(f"{m:>5}  {label}")


def read_fraction(raw):
    try:
        return Fraction(raw)
    except (ValueError, ZeroDivisionError) as exc:
        raise ArgumentTypeError("use a fraction such as 1/20 or a decimal such as .05") from exc


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--n", type=int, default=24, help="population size, 2 to 100")
    parser.add_argument("--alt", type=int, help="K1; default is ceil(2N/3)")
    parser.add_argument("--alpha", type=read_fraction, default=Fraction(1, 20))
    parser.add_argument("--step", type=int, default=1, help="draws between sequential looks")
    parser.add_argument("--look", type=int, help="single fixed look, default floor(N/2)")
    parser.add_argument("--blue", type=int, help="report only this true K; default is every K")
    parser.add_argument("--replay", metavar="BY...", help="show first decisions on one complete order")
    args = parser.parse_args()
    try:
        d = Design(args.n, args.alt if args.alt is not None else (2 * args.n + 2) // 3,
                   args.alpha, args.step, args.look if args.look is not None else args.n // 2)
        if args.blue is not None and not 0 <= args.blue <= d.n:
            raise ValueError("true blue count must be in 0..N")
        if args.replay is not None:
            if args.blue is not None:
                raise ValueError("replay determines its own true blue count; omit --blue")
            trace(d, args.replay.upper())
            return
    except ValueError as exc:
        parser.error(str(exc))
    print(f"N={d.n}, H0: K<={d.n // 2}, K1={d.alt}, alpha={d.alpha}, "
          f"fixed look={d.look}, sequential spacing={d.step}")
    print("true K  rule   early confirmation  false confirm   mean draws")
    all_counts = {m: distributions(d, m) for m in METHODS}
    for k in range(d.n + 1) if args.blue is None else [args.blue]:
        for method in METHODS:
            early, mean = metrics(all_counts[method][k])
            false = f"{float(early):.4%}" if k <= d.n // 2 else "0.0000%"
            print(f"{k:6}  {method:5}  {float(early):17.4%}  {false:>13}  {float(mean):11.4f}")


if __name__ == "__main__":
    main()
