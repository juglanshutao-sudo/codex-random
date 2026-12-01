"""Exploratory paired sensitivity to repetition length at a fixed row or block budget."""
import argparse
import statistics
from itertools import accumulate
from pathlib import Path

from unseen_mass import FAMILIES, draw, estimates, observe, rng_for, weights_for, write_table


def study():
    for family in FAMILIES:
        w = weights_for(family)
        cw = tuple(accumulate(w))
        # All lengths within a replicate use prefixes of this one stream.
        streams = [draw(cw, 256, rng_for(55511, family, 256, 1, i, "sensitivity"))
                   for i in range(256)]
        for budget in ("256_rows", "64_blocks"):
            for b in (1, 2, 4, 8, 16):
                k = 256 // b if budget == "256_rows" else 64
                truth, gt_error, repair_error = [], [], []
                for stream in streams:
                    # Dummy holdout unused; only training-based errors are reported.
                    row = dict(n=k*b, block=b, **observe(w, stream[:k], b, [0]))
                    target = row["unseen_weight"] / row["total_weight"]
                    e = estimates(row)
                    truth.append(target)
                    gt_error.append(abs(e["good_turing"] - target))
                    repair_error.append(abs(e["block_gt"] - target))
                yield dict(family=family, budget=budget, block=b, n=k*b,
                           independent_labels=k, reps=len(streams),
                           mean_truth=statistics.mean(truth), gt_mae=statistics.mean(gt_error),
                           repaired_mae=statistics.mean(repair_error))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    write_table(args.out, list(study()))
