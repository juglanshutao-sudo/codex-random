"""Fixed-seed, paired study. Estimation receives only section observations and known radii."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

from sections import SectionModel, tv


def simulate(rng, radii, population, n, threshold):
    # Generate independent 3-D centers (only z is relevant), then intersect and censor.
    accepted = []
    remaining = n
    while remaining:
        batch = max(256, 3 * remaining)
        r = rng.choice(radii, batch, p=population)
        z = rng.uniform(-max(radii), max(radii), batch)
        hits = np.abs(z) <= r
        circles = np.sqrt(r[hits]**2 - z[hits]**2)
        keep = circles[circles >= threshold][:remaining]
        accepted.extend(keep)
        remaining -= len(keep)
    return np.asarray(accepted)


def write_csv(path, header, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    header = ["classes", "n", "threshold", "bins", "repeat", "method", "population_tv", "holdout_tv"]
    rows = []
    summary = []
    cases = [([1., 3.], [.5, .5]), ([1., 1.4, 2., 3.], [.35, .25, .25, .15])]
    for radii, truth in cases:
        k = len(radii)
        for n in [200, 2000]:
            for ti, threshold in enumerate([0, .8]):
                by_layout = {"equal": [], "warped": []}
                for rep in range(32):
                    seed = np.random.SeedSequence([30103, k, n, ti, rep])
                    train_seed, test_seed = seed.spawn(2)
                    train, test = (simulate(np.random.default_rng(s), radii, truth, n, threshold)
                                   for s in [train_seed, test_seed])
                    for layout, power in [("equal", 1), ("warped", 1.5)]:
                        edges = threshold + (max(radii) - threshold) * np.linspace(0, 1, 13)**power
                        model = SectionModel(radii, edges)
                        estimates = model.estimate(train)
                        holdout = model.histogram(test)
                        scores = []
                        for method, p in estimates.items():
                            a, b = tv(p, truth), tv(model.predict(p), holdout)
                            scores.append([a, b])
                            rows.append([k, n, threshold, layout, rep, method, a, b])
                        by_layout[layout].append(scores)
                        if (k, n, ti, rep, layout) == (2, 200, 0, 0, "equal"):
                            write_csv(out / "circles.csv", ["section_radius"], zip(train))
                for layout, values in by_layout.items():
                    v = np.asarray(values)
                    wins = int((v[:, 2, 0] < v[:, 0, 0]).sum())
                    for j, method in enumerate(["nearest", "size_only", "corrected"]):
                        mean_a, mean_b = v[:, j, :].mean(axis=0)
                        median_a = np.median(v[:, j, 0])
                        std_a = np.std(v[:, j, 0], ddof=1)
                        summary.append([k, n, threshold, layout, method, mean_a, median_a, std_a,
                                        mean_b, wins if j == 2 else ""])
    write_csv(out / "replicates.csv", header, rows)
    write_csv(out / "summary.csv", ["classes", "n", "threshold", "bins", "method", "mean_population_tv",
                                    "median_population_tv", "sd_population_tv", "mean_holdout_tv",
                                    "wins_vs_nearest_of_32"], summary)
    # Coarse bins admit many indistinguishable mixtures, even with zero observation noise.
    radii, truth = cases[1]
    model = SectionModel(radii, [0, 1.5, 3])
    y = model.predict(truth)
    bounds = model.equivalent_populations(y)
    lo, hi = bounds[0]["min_population"], bounds[0]["max_population"]
    witness = {"radii": radii, "edges": model.edges.tolist(), "original_population": truth,
               "bin_fractions": y.tolist(), "ranges": bounds, "first_class_witness_tv": tv(lo, hi),
               "witness_prediction_tv": tv(model.predict(lo), model.predict(hi))}
    (out / "coarse.json").write_text(json.dumps(witness, indent=2) + "\n")
    print(f"{len(rows)} method-replicates; {len(summary)} summary rows")
    for row in summary:
        if row[0] == 2 and row[2:5] == [0, "equal", "corrected"]:
            print(f"n={row[1]} corrected wins={row[-1]}/32 mean TV={row[5]:.5f}")
    print(f"coarse-bin witness population TV={tv(lo, hi):.6f} prediction TV={witness['witness_prediction_tv']:.2e}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path("examples"))
    run(parser.parse_args().out)
