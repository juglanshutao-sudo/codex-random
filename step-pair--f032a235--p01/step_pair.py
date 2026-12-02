"""Analyze one oscillator and optionally export the five physical-time trajectories."""
import argparse
import csv
import json
import math
import re
from fractions import Fraction

from gain import EnergyEnvelope
from model import floquet
from timepath import observe, trajectories


def number(text):
    # Bound exponent and size before Fraction constructs large integer powers.
    if len(text) > 90 or not re.fullmatch(r'[+-]?(?:(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d{1,2})?|\d+/\d+)', text):
        raise argparse.ArgumentTypeError("use a decimal or a/b (up to 90 characters, exponent up to 99)")
    try:
        value = Fraction(text)
    except (ValueError, ZeroDivisionError) as exc:
        raise argparse.ArgumentTypeError("invalid rational number") from exc
    return value


def finite_state(text):
    value = float(text)
    if not math.isfinite(value):
        raise argparse.ArgumentTypeError("initial state must be finite")
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--omega", type=number, default=Fraction(1))
    parser.add_argument("--h1", type=number, required=True)
    parser.add_argument("--h2", type=number, required=True)
    parser.add_argument("--cycles", type=int, default=32)
    parser.add_argument("--x0", type=finite_state, default=1.)
    parser.add_argument("--v0", type=finite_state, default=0.)
    parser.add_argument("--csv", metavar="PATH", help="save all five trajectories")
    args = parser.parse_args()
    if args.omega <= 0 or not (1 <= args.cycles <= 1_000_000):
        parser.error("need positive omega and 1–1000000 full cycles")
    u, w = args.omega*args.h1, args.omega*args.h2
    try:
        half, label, growth, rho = floquet(u, w)
        log_gain = EnergyEnvelope.from_steps(u, w).log_gain(args.cycles)
        frequency = float(args.omega)
        period = float(args.h1 + args.h2)
        if not math.isfinite(2*max(float(args.h1), float(args.h2))*args.cycles):
            raise ValueError("physical time exceeds floating point range")
        obs = observe(float(u), float(w), [args.cycles])
        if args.csv:
            rows = trajectories(frequency, float(args.h1), float(args.h2),
                                args.cycles, args.x0, args.v0)
            with open(args.csv, "w", newline="", encoding="utf-8") as handle:
                first = next(rows)
                writer = csv.DictWriter(handle, fieldnames=list(first))
                writer.writeheader()
                writer.writerow(first)
                writer.writerows(rows)
    except (ValueError, OSError, ArithmeticError) as exc:
        parser.error(str(exc))
    print(json.dumps({"u":str(u), "w":str(w), "half_trace_exact":str(half),
                      "class":label, "spectral_radius":rho, "log_growth_per_cycle":growth,
                      "log_growth_per_time":growth/period, "cycles":args.cycles,
                      "log_frobenius_observed":obs[args.cycles][0],
                      "log_max_energy_ratio_at_end":log_gain}, indent=2))


if __name__ == "__main__":
    main()
