"""Cross-check published count archives, candidate curves and final trial tables."""
import argparse
import csv
import gzip
import json
from collections import defaultdict
from pathlib import Path

import numpy as np


def audit(root):
    summary = json.loads((root/"summary.json").read_text())
    steps = summary["iterations"]
    with gzip.open(root/"curves.csv.gz", "rt", encoding="utf8") as f:
        groups = defaultdict(list)
        for r in csv.DictReader(f):
            groups[(r["partition"],r["family"],float(r["exposure"]),int(r["sample"]),float(r["kernel_factor"]))].append(r)
    with (root/"trials.csv").open() as f:
        records = list(csv.DictReader(f))
    expected_rows = 3*3*3*summary["ntest_per_family_light"]
    if len(records) != expected_rows:
        raise ValueError("wrong holdout row count")
    fixed = {}
    for light in (0.5, 2., 8.):
        dev = [[float(r["object_nmse"]) for r in curve] for key, curve in groups.items()
               if key[0] == "development" and key[2] == light]
        fixed[light] = steps[int(np.argmin(np.mean(dev, axis=0)))]
        if fixed[light] != summary["tuned_by_exposure"][str(light)]:
            raise ValueError(f"development baseline disagrees at exposure {light}")
    seen = set()
    acquisitions = {}
    with np.load(root/"acquisitions.npz") as data:
        for r in records:
            part, family = r["partition"], r["family"]
            light, i, factor = float(r["exposure"]), int(r["sample"]), float(r["kernel_factor"])
            key = (part, family, light, i, factor)
            if key in seen:
                raise ValueError(f"duplicate trial {key}")
            seen.add(key)
            curves = groups[key]
            if [int(c["iteration"]) for c in curves] != steps:
                raise ValueError(f"candidate grid mismatch in {key}")
            err = np.array([float(c["object_nmse"]) for c in curves])
            risk = np.array([float(c["sensor_nll"]) for c in curves])
            for method, k in (("selected",steps[risk.argmin()]), ("oracle",steps[err.argmin()]),
                              ("fixed10",10),("tuned",fixed[light])):
                if k != int(r[method+"_step"]) or float(r[method+"_nmse"]) != err[steps.index(k)]:
                    raise ValueError(f"wrong {method} in {key}")
            prefix = f"{part}_{family}_{light:g}"
            if prefix not in acquisitions:
                totals = data[prefix+"_counts"]
                fits = data[prefix+"_fit"]
                if (fits < 0).any() or (fits > totals).any():
                    raise ValueError(f"invalid split in {prefix}")
                acquisitions[prefix] = totals, fits
            totals, fits = acquisitions[prefix]
            if (totals[i].sum(), fits[i].sum(), (totals[i]-fits[i]).sum()) != tuple(int(r[k]) for k in ("total","fit","valid")):
                raise ValueError(f"wrong count totals in {key}")
    print(f"{len(records)} holdout rows, {len(groups)} curves and {len(groups)*len(steps)} candidate fits agree.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    audit(parser.parse_args().path)
