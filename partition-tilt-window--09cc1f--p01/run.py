"""Command-line entry point for a single bounded, replayable sampling run."""
import argparse
import json
from fractions import Fraction

from partitions import acceptance
from sampler import CountedRandom, Sampler, retained_size


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--n", type=int, default=12)
    p.add_argument("--k", type=int, default=3)
    p.add_argument("--q", default="2/3")
    p.add_argument("--method", choices=["whole", "window", "dp"], default="window")
    p.add_argument("--mode", choices=["exact", "exact-prefix", "float"], default="exact")
    p.add_argument("--seed", type=int, default=17)
    p.add_argument("--batch", type=int, default=8)
    p.add_argument("--trace", type=int, default=12)
    p.add_argument("--limit", type=int, default=2_000_000)
    a = p.parse_args()
    try:
        q = Fraction(a.q)
        sampler = Sampler(a.n, a.k, q, a.method, a.mode)
        rng = CountedRandom(a.seed)
        result = sampler.draw(rng, a.batch, a.limit, a.trace)
        rate = Fraction(1) if a.method == "dp" else acceptance(a.n, sampler.k, q)
        # Avoid interpreter decimal digit limits on very large exact fractions.
        ratio = str(rate) if max(rate.numerator.bit_length(), rate.denominator.bit_length()) < 12000 else None
        result.update({"input": vars(a), "effective_k": sampler.k, "requested_bits": rng.bits,
                       "retained_bytes_estimate": retained_size(sampler),
                       "theoretical_acceptance": float(rate), "theoretical_acceptance_fraction": ratio})
        print(json.dumps(result, indent=2))
    except (ValueError, ZeroDivisionError, RuntimeError, OverflowError) as err:
        p.exit(2, f"error: {err}\n")


if __name__ == "__main__":
    main()
