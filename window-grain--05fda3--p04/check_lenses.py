"""Check the production per-map counts against analytic pair overlaps."""
import argparse
import csv
import json
from pathlib import Path
import numpy as np

from v0_check import small_disk_variance
from window_grain import draw_maps, MODELS


def check(directory, output):
    parameters = json.loads((directory/"run.json").read_text())
    m = min(parameters["sizes"])
    with np.load(directory/f"counts_m{m}.npz") as archive:
        counts = archive["counts"]
        radii = archive["radii"]
    if m > 24 or not (radii < .25).any():
        raise ValueError("choose m <= 24 and at least one r < 1/4 for the pair audit")
    differences = {}
    writer = csv.writer(output)
    writer.writerow(["m","model","group","radius","lens","sample_variance","error"])
    for group in range(min(len(counts), 8)):
        maps, _ = draw_maps(m, parameters["jitter"], parameters["seed"], group)
        for model, points in enumerate(maps):
            for i, r in enumerate(radii):
                if r >= .25:
                    continue
                exact = small_disk_variance(points, r)
                sample = counts[group,model,0,:,:,i].var(axis=1, ddof=1).mean()
                delta = sample - exact
                differences.setdefault((model,r), []).append(delta)
                writer.writerow([m, MODELS[model], group, r, exact, sample, delta])
    import sys
    alerts = 0
    for (model, r), sample in differences.items():
        se = np.std(sample, ddof=1)/np.sqrt(len(sample))
        alert = abs(np.mean(sample)) > 4.5 * se + 1e-10
        print(f"{MODELS[model]}, r={r:.6f}, n={len(sample)}, mean_error={np.mean(sample):.6f}, SE={se:.6f}, alert={alert}", file=sys.stderr)
        alerts += int(alert)
    if alerts:
        raise SystemExit("inspect lens agreement")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    args = parser.parse_args()
    import sys
    check(args.results, sys.stdout)
