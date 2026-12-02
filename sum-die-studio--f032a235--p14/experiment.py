"""Regenerate all synthetic records, train only on training rows, then evaluate."""
import argparse
import csv
from pathlib import Path
import random
import statistics
from die import FAIR, fit
from studio import atomic_write, json_text, nll, records_csv

TRUTHS = {"fair": FAIR, "loaded": (.07, .08, .12, .15, .20, .38)}


def simulate(p, seed, size, prefix):
    rng = random.Random(seed)
    rows = []
    for i in range(size):
        rolls = 2 + i % 3
        total = sum(rng.choices(range(1, 7), weights=p, k=rolls))
        rows.append((f"{prefix}-{i+1:04d}", rolls, total))
    return rows


def experiment(out):
    out.mkdir(parents=True, exist_ok=True)
    data = out / "raw"
    data.mkdir(exist_ok=True)
    results = []
    for condition, truth in TRUTHS.items():
        for seed in (17, 41, 89):
            prefix = f"{condition}-{seed}"
            train = simulate(truth, seed, 600, prefix+"-train")
            test = simulate(truth, seed + 10000, 900, prefix+"-test")
            atomic_write(data / (prefix+"-train.csv"), records_csv(train))
            atomic_write(data / (prefix+"-test.csv"), records_csv(test))
            for size in (24, 600):
                fitted = fit(train[:size])
                p = fitted["p"]
                learned, fair, oracle = (nll(q, test) for q in (p, FAIR, truth))
                run = fitted["runs"][fitted["selected"]]
                results.append(dict(condition=condition, seed=seed, size=size,
                                    fitted_nll=learned, fair_nll=fair, oracle_nll=oracle,
                                    gain=fair-learned, tv=sum(abs(a-b) for a,b in zip(p,truth))/2,
                                    steps=run["steps"], converged=run["converged"],
                                    **{f"p{i}": x for i,x in enumerate(p,1)}))
    with (out / "scores.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=results[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(results)
    for condition in TRUTHS:
        for size in (24, 600):
            subset = [r for r in results if r["condition"] == condition and r["size"] == size]
            print(condition, size, *(f"{statistics.mean(r[k] for r in subset):.6f}"
                                    for k in ("fitted_nll", "fair_nll", "oracle_nll", "tv")))
    sparse = [(f"x{i}", 2, 2) for i in range(12)]
    ambiguous = [(f"x{i}", 2, 7) for i in range(12)]
    atomic_write(out / "counterexamples.json", json_text(
        dict(only_twos=fit(sparse), only_sevens=fit(ambiguous))))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    experiment(parser.parse_args().output)
