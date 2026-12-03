"""Run in the reviewed project directory: python3 -B reviews/method-probe.py"""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def run(target, *args):
    subprocess.run([sys.executable, "-B", "echo.py", *args, "--out", str(target)], check=True)
    return json.loads((target / "summary.json").read_text())


with tempfile.TemporaryDirectory() as work:
    root = Path(work)
    for age in (23, 62):
        path = root / f"two-{age}.csv"
        with path.open("w") as stream:
            writer = csv.writer(stream)
            writer.writerow(["year", "age", "count"])
            for year in (2010, 2020):
                for a in range(21, 65):
                    writer.writerow([year, a, 100 + 900 * (year == 2020 and a == age)])
        s = run(root / f"read-{age}", "analyze", str(path))
        print("second_only", age, s["diagnosis"], s["scores"], "anchors", len(s["score_first_ages"]))
    for gap in (1, 2, 5):
        worlds = []
        for i, flags in enumerate(([], ["--matched"])):
            dest = root / f"sim-{gap}-{i}"
            s = run(dest, "simulate", "--gap", str(gap), "--base", "80", "--rounding", "1/4", *flags)
            observed = list(csv.DictReader((dest / "observed.csv").open()))
            worlds.append([r for r in observed if r["year"] == "2010"])
            print(gap, flags, s["whipple"]["2010"]["index"], s["diagnosis"])
        assert worlds[0] == worlds[1]
