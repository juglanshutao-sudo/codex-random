"""Replay the two predeclared questions for the bundled study from raw CSV only."""
import argparse
import csv
import hashlib
import itertools
import json
import math
from pathlib import Path

# A changed sampling design answers a different question.
DESIGN_SHA = "a9506aef67561b54680aee32e04ccc68dbce938267d0a4be25620576c19ecde6"
METHODS = ("edges", "crofton2", "crofton4")


def run(directory):
    design_bytes = (directory / "design.json").read_bytes()
    if hashlib.sha256(design_bytes).hexdigest() != DESIGN_SHA:
        raise ValueError("this report requires the original predeclared study design")
    design = json.loads(design_bytes)
    expected = set(itertools.product(
        (shape["id"] for shape in design["shapes"]), design["pitches"],
        design["angles_deg"], design["phases"], design["phases"]))
    with (directory / "raw.csv").open(encoding="utf-8", newline="") as handle:
        pairs = {}
        for r in csv.DictReader(handle):
            key = (r["shape_id"], *(float(r[f]) for f in ("pitch", "angle_deg", "phase_x", "phase_y")))
            if key not in expected:
                raise ValueError(f"unregistered case: {key}")
            if r["method"] not in METHODS:
                raise ValueError(f"unregistered estimator: {r['method']}")
            errors = pairs.setdefault(key, {})
            if r["method"] in errors:
                raise ValueError("duplicate case/method")
            truth, estimate = float(r["truth"]), float(r["estimate"])
            if not (math.isfinite(truth) and math.isfinite(estimate) and truth > 0 and estimate >= 0):
                raise ValueError(f"invalid length in case: {key}")
            errors[r["method"]] = abs(estimate - truth) / truth * 100
    if pairs.keys() != expected or any(set(v) != set(METHODS) for v in pairs.values()):
        raise ValueError("missing case or estimator")
    print("Primary | physical width 32, pitch 1, 128 angle/phase cases per ellipse")
    print("shape         method      mean abs %   worst abs %    worst angle, px, py")
    supported = True
    for shape in ("oval_2_1", "oval_4_1"):
        cases = {k[2:]: v for k, v in pairs.items() if k[:2] == (shape, 1)}
        metrics = {}
        for m in METHODS:
            worst = max(cases, key=lambda k: cases[k][m])
            mean = math.fsum(v[m] for v in cases.values()) / len(cases)
            metrics[m] = mean, cases[worst][m]
            print(f"{shape:12}  {m:9}  {mean:10.4f}  {cases[worst][m]:12.4f}    {worst}")
        for m in ("edges", "crofton2"):
            supported &= all(x < y for x, y in zip(metrics["crofton4"], metrics[m]))
    print("H1:", "supported on the specified grid" if supported else "refuted on the specified grid")
    worse = [(v["crofton4"] - v["crofton2"], k, v) for k, v in pairs.items()
             if v["crofton4"] >= v["crofton2"]]
    if worse:
        gap, key, values = max(worse, key=lambda item: item[0])
        print(f"H2: refuted; {len(worse)}/{len(pairs)} cases where four fails strict improvement")
        print("Largest reversal (shape, pitch, degrees, px, py):", key)
        print(f"two={values['crofton2']:.4f}% four={values['crofton4']:.4f}%  gap={gap:.4f} percentage points")
    else:
        print("H2: supported on the specified grid")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    try:
        run(args.directory)
    except (ValueError, OSError, KeyError) as exc:
        parser.exit(2, f"error: {exc}\n")
