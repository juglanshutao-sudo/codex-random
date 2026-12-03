"""Trace a leading-digit word back to exact intervals of starting significands."""
import argparse
import json
import math
from fractions import Fraction
from pathlib import Path
from pairs import core


def window(base, word):
    if type(base) is not int or not 1 <= base <= 10**18:
        raise ValueError("base must be an integer in 1..10^18")
    if not 1 <= len(word) <= 12 or any(d not in "123456789" for d in word):
        raise ValueError("word must contain 1..12 digits in 1..9")
    if core(base) == 1:
        probability = float(all(d == "1" for d in word))
        return {"model": "constant orbit", "initial_significand": 1,
                "possible": bool(probability), "probability": probability,
                "independent_probability": probability}
    intervals = [(Fraction(1), Fraction(10))]
    factor = 1
    for digit in map(int, word):
        decade = 10 ** (len(str(factor)) - 1)
        candidates = [(Fraction(digit * q, factor), Fraction((digit + 1) * q, factor))
                      for q in (decade, 10 * decade)]
        intersection = []
        for lo, hi in intervals:
            for left, right in candidates:
                lower, upper = max(lo, left), min(hi, right)
                if lower < upper:
                    intersection.append((lower, upper))
        intervals = intersection
        factor *= base
    mass = math.fsum(math.log1p(float((hi-lo)/lo))/math.log(10) for lo, hi in intervals)
    independent = math.prod(math.log1p(1/int(d))/math.log(10) for d in word)
    return {"model": "uniform log-significand", "possible": bool(intervals),
            "intervals_left_closed_right_open": [[str(l), str(r)] for l, r in intervals],
            "probability": mass, "independent_probability": independent}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("base", type=int)
    cli.add_argument("word", help="one through twelve consecutive leading digits")
    cli.add_argument("--sample", type=Path, help="count overlapping occurrences in a pairs.py JSON")
    args = cli.parse_args()
    try:
        result = window(args.base, args.word)
        if args.sample:
            sample = json.loads(args.sample.read_text())
            if sample["base"] != args.base:
                raise ValueError("sample and requested base differ")
            digits = sample["digits"]
            if len(digits) != sample["length"] or any(d not in "123456789" for d in digits):
                raise ValueError("invalid digit sequence in sample")
            trials = max(0, len(digits) - len(args.word) + 1)
            hits = [i for i in range(trials) if digits.startswith(args.word, i)]
            result.update(sample_windows=trials, sample_hits=len(hits),
                          first_exponent=None if not hits else sample["start"] + hits[0])
        print(json.dumps(dict(base=args.base, word=args.word, **result), indent=2))
    except (ValueError, KeyError, OSError, TypeError) as exc:
        cli.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    main()
