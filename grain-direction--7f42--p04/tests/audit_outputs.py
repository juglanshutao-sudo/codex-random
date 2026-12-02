"""Audit persisted files, independently rebuilding metrics and selected contrasts."""
from collections import defaultdict
import argparse
import csv
import gzip
import json
from pathlib import Path

import numpy as np

parser = argparse.ArgumentParser()
parser.add_argument("root", type=Path)
args = parser.parse_args()
config = json.loads((args.root / "protocol.json").read_text())
point_errors = defaultdict(list)
groups = set()
count = 0
with gzip.open(args.root / "trials.csv.gz", "rt") as stream:
    for row in csv.DictReader(stream):
        split, n, width = row["split"], row["budget"], row["width_deg"]
        f, truth = float(row["frequency"]), float(row["truth"])
        angle = np.radians(float(row["world_deg"]))
        groups.add((split, n, f, width, int(row["trial"])))
        value = 0.5
        for h, amplitude in config[split + "_harmonics"]:
            value += amplitude * np.sin(float(row[f"phase{h}_rad"])) * np.sinc(h*f*np.cos(angle)) * np.sinc(h*f*np.sin(angle))
        np.testing.assert_allclose(value, truth, atol=5e-15, rtol=0)
        for method in ("uniform", "square", "rectangle", "sobol"):
            error = (float(row[method]) - truth) ** 2
            point_errors[split, n, row["frequency"], width, method].append(error)
            point_errors[split, n, "all", width, method].append(error)
        count += 1
expected = sum(len(config[s+"_frequencies"]) for s in ("design","holdout")) * len(config["widths_deg"]) * len(config["budgets"]) * config["trials"]
assert len(groups) == count == expected
means = {}
with (args.root / "metrics.csv").open() as stream:
    for row in csv.DictReader(stream):
        key = tuple(row[k] for k in ("split","budget","frequency","width_deg","method"))
        errors = point_errors.pop(key)
        assert len(errors) == int(row["textures"])
        means[key] = np.mean(errors)
        np.testing.assert_allclose([means[key], np.quantile(errors, 0.9)], [float(row["mse"]), float(row["p90_sq_error"])])
assert not point_errors
with (args.root / "contrasts.csv").open() as stream:
    for row in csv.DictReader(stream):
        k = (row["split"], row["budget"], "all", row["width_deg"])
        delta = means[k + ("rectangle",)] - means[k + ("square",)]
        np.testing.assert_allclose(float(row["delta_mse"]), delta, rtol=1e-11, atol=1e-16)
        assert float(row["lower95"]) <= delta <= float(row["upper95"])
print(f"{count} unique texture/width measurements; {4*count} method estimates")
print(f"{len(means)} MSE/p90 condition summaries reconstructed")
