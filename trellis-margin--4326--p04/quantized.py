"""Exploratory matched 2-bit BPSK quantization at thresholds -1, 0, 1."""
import argparse
import math
from pathlib import Path

from codec import decode
from experiment import DB, FRAMES, PAYLOAD, RATE, SEEDS, error_count, export_csv, simulate


def bin_llrs(sigma):
    """Log P(bin|+1)/P(bin|-1) for [0,1) and [1,infinity)."""
    def upper_tail(threshold, symbol):
        return .5 * math.erfc((threshold - symbol) / (math.sqrt(2) * sigma))

    strong_plus, strong_minus = (upper_tail(1, symbol) for symbol in (1, -1))
    weak_plus = upper_tail(0, 1) - strong_plus
    weak_minus = upper_tail(0, -1) - strong_minus
    return math.log(weak_plus / weak_minus), math.log(strong_plus / strong_minus)


def quantize(received, levels):
    return [(1 if y >= 0 else -1) * levels[abs(y) >= 1] for y in received]


def study(out):
    out.mkdir(parents=True, exist_ok=False)
    rows, conditions = [], []
    for db in DB:
        levels = bin_llrs((2 * RATE * 10 ** (db / 10)) ** -.5)
        errors = []
        for seed in SEEDS:
            for frame in range(FRAMES):
                trial = simulate(db, seed, frame)
                qbits = decode(quantize(trial["rx"], levels), "soft")
                counts = [error_count(trial["message"], candidate)
                          for candidate in (trial["hard"], qbits, trial["soft"])]
                rows.append(dict(db=db, seed=seed, frame=frame, hard_errors=counts[0],
                                 two_bit_errors=counts[1], soft_errors=counts[2]))
                errors.append(counts)
        fail = [sum(count > 0 for count in method) for method in zip(*errors)]
        conditions.append(dict(db=db, frames=len(errors), hard_failed=fail[0],
                               two_bit_failed=fail[1], soft_failed=fail[2],
                               two_bit_fer=fail[1]/len(errors),
                               two_bit_ber=sum(row[1] for row in errors)/(PAYLOAD*len(errors)),
                               weak_llr=levels[0], strong_llr=levels[1]))
    export_csv(out / "frames.csv", rows)
    export_csv(out / "conditions.csv", conditions)
    for condition in conditions:
        print(condition)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="new directory")
    study(parser.parse_args().out)
