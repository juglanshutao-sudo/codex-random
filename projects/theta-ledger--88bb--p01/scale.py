"""Hold k=64 and J=1/3 fixed while changing n/k and the encoding of IDs."""
import argparse
import csv
import random
from pathlib import Path

import numpy as np

from experiment import METHODS, model, sets
from theta import Plan, build, similarity


def run(out):
    rng = random.Random(180219)
    seeds = [rng.getrandbits(64) for _ in range(384)]
    summary = []
    with (out / "scale-trials.csv").open("w", newline="") as f:
        raw = csv.writer(f)
        raw.writerow(["n","layout","seed","method","estimate"])
        for n in (96, 384, 1536):
            a, b = sets(n, n//3, n//3)
            # Draw without replacement; both sets use the identical lookup table.
            id_rng = random.Random(14017+n)
            labels = set()
            while len(labels) < n:
                labels.add(id_rng.getrandbits(64))
            random_ids = list(sorted(labels))
            id_rng.shuffle(random_ids)
            for layout, table in (("sequential", np.arange(n, dtype=np.uint64)),
                                  ("scattered", np.array(random_ids, dtype=np.uint64))):
                errors = {m: [] for m in METHODS}
                left, right = np.sort(table[a]), np.sort(table[b])
                for seed in seeds:
                    plan = Plan(64, seed)
                    for m in METHODS:
                        est = similarity(build(left, plan, m), build(right, plan, m))
                        raw.writerow((n, layout, seed, m, est))
                        errors[m].append(est - 1/3)
                rmses = [np.sqrt(np.mean(np.square(errors[m]))) for m in METHODS]
                ideals = [model(n, n//3, 64, m)[0] for m in METHODS]
                summary.append([n, layout, *rmses, rmses[0]/rmses[1], ideals[0]/ideals[1]])
    with (out / "scale.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["n","layout","bottom_rmse","minhash_rmse","ratio","ideal_ratio"])
        writer.writerows(summary)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", required=True, type=Path)
    out = p.parse_args().out
    out.mkdir(parents=True, exist_ok=True)
    run(out)
