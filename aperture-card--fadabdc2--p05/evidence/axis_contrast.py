"""Cross-check the fitted sky direction with median within-row and column contrasts."""
import argparse
import itertools
import json
from pathlib import Path
from statistics import median
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def contrast(samples, group_axis, value_axis, separation):
    slopes = []
    for _, sector in itertools.groupby(sorted(samples,key=lambda p:p[group_axis]),lambda p:p[group_axis]):
        line = sorted(sector,key=lambda p:p[value_axis])
        low, high = line[0], line[-1]
        delta = high[value_axis] - low[value_axis]
        if delta >= separation:
            slopes.append((high["value"] - low["value"])/delta)
    return median(slopes) if slopes else None


def compare(image, sources, hdu):
    command = [sys.executable, "-B", str(ROOT/"aperture_card.py"),str(image),str(sources),
               "--hdu", str(hdu), "--format", "json", "--pixels"]
    report = json.loads(subprocess.check_output(command, text=True))
    rows = []
    for source in report["sources"]:
        retained = [p for p in source["pixels"] if p["sky_disposition"] == "used"]
        dx = contrast(retained, "y", "x", source["sky_inner"])
        dy = contrast(retained, "x", "y", source["sky_inner"])
        fit = source["sky_direction"]
        rows.append(dict(id=source["id"], status=fit["status"], plane_dx=fit.get("dx"), plane_dy=fit.get("dy"),
                         contrast_dx=dx, contrast_dy=dy))
    return rows


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--m67", type=Path)
    args=parser.parse_args()
    rows=compare(ROOT/"examples/wfpc2.fits",ROOT/"examples/wfpc2.csv",1)
    if args.m67:
        rows+=compare(args.m67,ROOT/"examples/m67.csv",0)
    print(json.dumps(rows,indent=2))
