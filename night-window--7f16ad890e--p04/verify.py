"""Audit saved trial decisions, calibration order statistics and control examples."""
import argparse
import csv
import gzip
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

root = Path(__file__).resolve().parent


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", newline="") as file:
        yield from csv.DictReader(file)


def controls(folder):
    curves = defaultdict(list)
    spectra = defaultdict(list)
    for row in read(folder / "demo_curves.csv"):
        curves[row["cadence"], row["band"]].append(row)
    for row in read(folder / "demo_spectra.csv.gz"):
        spectra[row["cadence"], row["band"], row["method"]].append(row)
    maxerr = 0
    for (cadence, band), curve in curves.items():
        t = np.array([float(r["day"]) for r in curve])
        y = np.array([float(r["brightness"]) for r in curve])
        grid = np.arange(np.ceil(t[0]*16), np.floor(t[-1]*16)+1)/16
        regular = np.interp(grid, t, y)
        regular -= np.mean(regular)
        for method in ["gls","interpolated"]:
            rows = spectra[cadence, band, method]
            assert len(rows) == 357, "incomplete frequency grid"
            for row in rows:
                w = 2 * np.pi * float(row["frequency"])
                if method == "gls":
                    x = np.column_stack((np.cos(w*t), np.sin(w*t), np.ones_like(t)))
                    fit = x @ np.linalg.lstsq(x,y,rcond=None)[0]
                    score = 1 - np.sum((y-fit)**2)/np.sum((y-y.mean())**2)
                else:
                    amp = np.sum(regular*np.exp(-1j*w*grid))
                    score = np.abs(amp)**2/(len(grid)*np.sum(regular**2))
                maxerr = max(maxerr, abs(score-float(row["power"])))
    assert len(curves) == 6 and maxerr < 1e-11, maxerr
    print(f"6 fixed examples, 4,284 independently recomputed powers; maximum error {maxerr:.3g}")


def audit(folder):
    thresholds = {}
    for r in read(folder / "thresholds.csv"):
        thresholds[r["template"],r["cadence"],r["method"]] = (float(r["cutoff"]),float(r["frequency_tolerance"]))
    groups = defaultdict(list)
    validation = Counter()
    totals = Counter()
    for r in read(folder / "noise.csv.gz"):
        key = (r["template"],r["cadence"],r["method"])
        power = float(r["peak_power"])
        flag = int(power > thresholds[key][0])
        assert flag == int(r["above_cutoff"]), r
        if r["split"] == "calibration":
            groups[key].append(power)
        else:
            validation[key[1:]] += flag
            totals[key[1:]] += 1
    assert len(groups) == len(thresholds) == 48
    for key, powers in groups.items():
        assert len(powers) == 399 and sorted(powers)[379] == thresholds[key][0]
    for r in read(folder / "null_validation.csv"):
        key = r["cadence"], r["method"]
        assert totals[key] == int(r["n"]) == 1024 and validation[key] == int(r["false_alarms"])
    counts = Counter()
    for r in read(folder / "injections.csv.gz"):
        group = r["cadence"],r["band"],r["method"]
        limit, tol = thresholds[r["template"],r["cadence"],r["method"]]
        truth, peak = float(r["true_frequency"]), float(r["peak_frequency"])
        aliases = [abs(truth + k) for k in (-2,-1,1,2) if 4/192 <= abs(truth+k) <= 360/192]
        if float(r["peak_power"]) <= limit:
            label = "miss"
        elif abs(peak-truth) <= tol:
            label = "truth"
        elif any(abs(peak-f) <= tol for f in aliases):
            label = "daily_alias"
        else:
            label = "other"
        assert label == r["class"], r
        counts[group, label] += 1
    assert sum(counts.values()) == 12_288
    for r in read(folder / "summary.csv"):
        group = r["cadence"],r["band"],r["method"]
        assert all(counts[group,k] == int(r[k]) for k in ("miss","truth","daily_alias","other"))
    print("Verified 48 conditional thresholds, 6,144 validation maxima and 12,288 injection classifications")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=root / "results")
    args = parser.parse_args()
    controls(args.out)
    audit(args.out)
