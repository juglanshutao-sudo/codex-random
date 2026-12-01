"""Independent check of Chord Error trial data. Run inside its directory or pass a commit."""
import csv
import io
import json
from pathlib import Path
import statistics
import subprocess
import sys

import numpy as np


def read(path):
    if len(sys.argv) > 1:
        return subprocess.check_output(["git", "show", sys.argv[1] + ":chord-error--5abd1a--p04/" + path]).decode()
    return Path(path).read_text()


def curve(points, t):
    # Evaluate Cartesian coordinates by repeated affine interpolation.
    row = np.broadcast_to(points, (len(t), 4, 2))
    factor = t[:, None, None]
    for _ in range(3):
        row = row[:, :-1] * (1 - factor) + row[:, 1:] * factor
    return row[:, 0]


def nearest(points, corners):
    best = np.full(len(points), np.inf)
    for a, b in zip(corners, corners[1:]):
        dx, dy = b - a
        d2 = dx*dx + dy*dy
        px, py = (points - a).T
        proj = px*dx + py*dy
        da = np.hypot(px, py)
        db = np.hypot(px-dx, py-dy)
        if d2:
            perpendicular = np.abs(px*dy-py*dx)/np.sqrt(d2)
            dist = np.where(proj <= 0, da, np.where(proj >= d2, db, perpendicular))
        else:
            dist = da
        best = np.minimum(best, dist)
    return best


curves = json.loads(read("evidence/v1/curves.json"))
rows = list(csv.DictReader(io.StringIO(read("evidence/v1/trials.csv"))))
primary = {}
largest = 0.0
for row in rows:
    points = np.array(curves[row["curve"]])
    grid = np.linspace(0, 1, 2049)
    corner_t = np.array(json.loads(row["knots"]))
    assert len(corner_t) == int(row["segments"]) + 1
    errors = nearest(curve(points, grid), curve(points, corner_t)) / np.linalg.norm(np.ptp(points, axis=0))
    error = np.max(errors)
    largest = max(largest, abs(error - float(row["max_distance_normalized"])))
    locus = round(float(row["worst_t"]) * 2048)
    assert abs(errors[locus] - error) < 1e-12
    if row["curve"].startswith("random-") and row["segments"] == "8":
        primary.setdefault(row["curve"], {})[row["method"]] = error
assert largest < 1e-12
ratios = [v["adaptive"] / v["uniform"] for v in primary.values()]
wins = sum(v["uniform"]-v["adaptive"]>1e-12 for v in primary.values())
print(f"{len(rows)} trials; max abs disagreement {largest:.3g}; K=8 median {statistics.median(ratios):.16f}, wins {wins}/{len(primary)}")
