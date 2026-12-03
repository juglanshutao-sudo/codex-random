"""Run in the reviewed project directory: python3 -B reviews/method-probe.py"""
import csv
import json
from fractions import Fraction as F
from pathlib import Path
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET

with tempfile.TemporaryDirectory() as work:
    root = Path(work)
    rows = [(F(0), 49, 0), (F(1, 2), 25, 12), (F("0.50"), 25, 13), (F(1), 1, 1)]
    path = root / "forecasts.csv"
    with path.open("w") as f:
        writer = csv.writer(f)
        writer.writerow(["p", "n", "events"])
        writer.writerows(rows)
    dest = root / "res"
    subprocess.run([sys.executable, "-B", "run.py", str(path), "--quantiles", "2",
                    "--out", str(dest)], check=True)
    s = json.loads((dest / "summary.json").read_text())
    assert F(s["scores"]["brier"]) == sum((p-y)**2 for p,n,k in rows for y in [1]*k+[0]*(n-k))/100
    masses = [r["n"] for r in csv.DictReader((dest/"bins.csv").open())]
    print("bin_counts", masses, "edges", s["edges"], "alternative_counts", [49, 51])
    text = ET.parse(dest / "reliability.svg").findall("{http://www.w3.org/2000/svg}text")
    print("plot_heading", text[0].text)
