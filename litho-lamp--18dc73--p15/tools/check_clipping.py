"""Read the shipped image products independently and compare every coordinate."""
import csv
import json
from pathlib import Path
import numpy as np
from PIL import Image

root = Path(__file__).resolve().parents[1]
edition = root / "demo/heron"
with (root/"examples/illustrative.csv").open() as f:
    observations = list(csv.DictReader(f))
bright = float(observations[0]["transmission"])
dark = float(observations[-1]["transmission"])
report = json.loads((edition/"report.json").read_text())
assert report["usable_linear_transmission"] == [dark, bright]
with Image.open(root/"examples/night-heron.pgm") as im:
    source = np.asarray(im, dtype=float)/255
target = np.where(source < .081, source/4.5, ((source+.099)/1.099)**(1/.45))
with Image.open(edition/"clipping.png") as im:
    mask = np.asarray(im)
with Image.open(edition/"predicted.pgm") as im:
    prediction = np.asarray(im)
classes = {"clipped_dark": target < dark, "in_range": (target>=dark)&(target<=bright),
           "clipped_bright": target > bright}
for name, region in classes.items():
    painted = (mask == report["clipping_map"]["rgb"][name]).all(axis=-1)
    assert np.array_equal(region, painted)
    assert int(region.sum()) == report[name]
    print(f"{name}: {region.sum()} identical coordinates and report count")
for grey, expected in [(prediction.min(), 78), (prediction.max(), 32)]:
    reachable = (prediction == grey) & classes["in_range"]
    assert int(reachable.sum()) == expected
    print(f"predicted grey {grey}: {expected} in-range targets at the same endpoint grey")
