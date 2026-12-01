"""Exact count distribution for independent Bernoulli trials and its approximations."""
from dataclasses import dataclass
from fractions import Fraction
import argparse
import json
from pathlib import Path
import sys

from mpmath import mp

ctx = mp.clone()
ctx.dps = 50
MAX_TRIALS = 256


def real(q):
    """Convert a rational without first converting through binary floating point."""
    return ctx.mpf(q.numerator) / q.denominator


def readable(value):
    return None if value is None else ctx.nstr(value, 24)


def probability(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, Fraction)):
        raise ValueError("give each probability as a decimal or a fraction")
    token = str(value)
    if len(token) > 40:
        raise ValueError("probability token too long")
    # Bound the exponent before Fraction converts scientific notation to an integer.
    if "e" in token.lower() and abs(int(token.lower().split("e")[-1])) > 12:
        raise ValueError("decimal exponents must be between -12 and 12")
    try:
        q = Fraction(token)
    except (ValueError, ZeroDivisionError) as err:
        raise ValueError("invalid probability: " + token) from err
    if not 0 <= q <= 1 or q.denominator > 10**12:
        raise ValueError("probabilities must be in [0,1] with denominator ≤ 10^12")
    return q


@dataclass(frozen=True)
class Counts:
    probabilities: tuple
    suffix: tuple
    denominator: int
    mean: Fraction
    variance: Fraction
    poisson_bound: Fraction

    @classmethod
    def build(cls, values):
        if not isinstance(values, (list, tuple)) or len(values) > MAX_TRIALS:
            raise ValueError(f"probabilities must be an array of at most {MAX_TRIALS} items")
        probs = tuple(probability(v) for v in values)
        weights = [1]
        den = 1
        for q in probs:
            a, b = q.numerator, q.denominator
            # Multiply the generating polynomial by (b-a)+az, in descending order.
            weights.append(0)
            for j in range(len(weights)-1, 0, -1):
                weights[j] = (b-a)*weights[j] + a*weights[j-1]
            weights[0] *= b-a
            den *= b
        suffix = weights + [0]
        for i in reversed(range(len(weights))):
            suffix[i] += suffix[i+1]
        mean = sum(probs, Fraction())
        squares = sum((q*q for q in probs), Fraction())
        return cls(probs, tuple(suffix), den, mean, mean-squares, min(Fraction(1), squares))

    def tail(self, k):
        if type(k) is not int:
            raise ValueError("threshold must be an integer")
        if k <= 0:
            return Fraction(1)
        if k > len(self.probabilities):
            return Fraction(0)
        return Fraction(self.suffix[k], self.denominator)

    def estimates(self, k):
        exact = self.tail(k)
        if abs(k) > 10000:
            raise ValueError("comparison supports thresholds between -10000 and 10000")
        mean = real(self.mean)
        if k <= 0:
            poisson = ctx.one
        elif not mean:
            poisson = ctx.zero
        else:
            poisson = ctx.gammainc(k, 0, mean, regularized=True)
        if not self.variance:
            normal = ctx.mpf(int(self.mean >= k))
        else:
            normal = ctx.erfc((k-ctx.mpf("0.5")-mean)/ctx.sqrt(2*real(self.variance))) / 2
        return exact, poisson, normal

    def errors(self, k, exact, poisson, normal):
        """Compute small differences near one in the complementary event."""
        if exact <= Fraction(1, 2):
            truth = real(exact)
            return poisson - truth, normal - truth
        complement = real(1 - exact)
        mean = real(self.mean)
        lower_poisson = (ctx.zero if k <= 0 else ctx.one if not mean
                         else ctx.gammainc(k, mean, ctx.inf, regularized=True))
        if self.variance:
            z = (mean - k + ctx.mpf("0.5")) / ctx.sqrt(2 * real(self.variance))
            lower_normal = ctx.erfc(z) / 2
        else:
            lower_normal = int(self.mean < k)
        return complement - lower_poisson, complement - lower_normal

    def report(self, k):
        exact, poisson, normal = self.estimates(k)
        truth = real(exact)
        row = {"threshold": k, "exact_fraction": str(exact), "exact": readable(truth)}
        for (name, estimate), error in zip((("poisson", poisson), ("normal_cc", normal)),
                                           self.errors(k, exact, poisson, normal)):
            row[name] = readable(estimate)
            row[name + "_error"] = readable(error)
            row[name + "_relative_error"] = readable(error/truth) if exact else None
        return row


def main():
    parser = argparse.ArgumentParser(description="Compare P(X ≥ k) for independent failures. Read a JSON probability array.")
    parser.add_argument("input", help="JSON file or - for stdin")
    parser.add_argument("thresholds", type=int, nargs="+")
    args = parser.parse_args()
    try:
        if args.input == "-":
            raw = sys.stdin.buffer.read(65537)
        else:
            with Path(args.input).open("rb") as source:
                raw = source.read(65537)
        if len(raw)>65536:
            raise ValueError("input exceeds 64 KiB")
        model = Counts.build(json.loads(raw, parse_float=str))
        rows = [model.report(k) for k in args.thresholds]
        print(json.dumps({"n":len(model.probabilities), "event":"X >= k", "mean":str(model.mean),
                          "variance":str(model.variance), "le_cam_absolute_bound":str(model.poisson_bound),
                          "thresholds":rows}, ensure_ascii=False, indent=2))
    except (OSError, ValueError, UnicodeError) as err:
        parser.exit(2, f"rare-count: {err}\n")


if __name__ == "__main__":
    main()
