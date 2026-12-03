#!/usr/bin/env python3
"""Exercise the public CLI, compare all swept values, optionally check SciPy."""
import argparse
import csv
import json
import math
from pathlib import Path
import subprocess
import tempfile
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent

def check(condition, message):
    if not condition:
        raise RuntimeError(message)

def node(*args, success=True):
    result = subprocess.run(["node", *map(str, args)], cwd=HERE, capture_output=True, text=True)
    check((result.returncode == 0) == success, f"{args} returned {result.returncode}: {result.stderr}")
    if not success:
        check("sideband-fold:" in result.stderr and " at " not in result.stderr,
              "expected an actionable CLI diagnostic")
    return result.stdout

def close(a, b):
    return math.isclose(a, b, rel_tol=2e-8, abs_tol=2e-10)

def csv_equivalent(a, b):
    with a.open(newline="") as left, b.open(newline="") as right:
        actual, expected = list(csv.reader(left)), list(csv.reader(right))
    check(len(actual) == len(expected) and actual[0] == expected[0], f"{a.name}: CSV dimensions/header")
    for n, (x, y) in enumerate(zip(actual[1:], expected[1:]), start=2):
        check(len(x) == len(y) == len(actual[0]), f"{a.name}: width at {n}")
        for col, one, two in zip(actual[0], x, y):
            if one == two:
                continue
            try:
                equivalent = close(float(one), float(two))
            except ValueError:
                equivalent = False
            check(equivalent, f"{a.name} row {n} {col}: {one} vs {two}")
    return len(actual)-1

def scipy_check(raw_path):
    import numpy as np
    from scipy.signal import hilbert

    groups = {}
    with raw_path.open() as stream:
        for row in csv.DictReader(stream):
            groups.setdefault(row["case"], []).append(row)
    for name, rows in groups.items():
        t, x, truth, fft, fit = (np.array([float(r[k]) for r in rows])
                                  for k in ["time_s","observed","truth","hilbert","fitted"])
        fm = 5 if name.endswith("-5") else 30
        carrier = np.cos(2*np.pi*20*t+0.2)
        c, s = np.cos(2*np.pi*fm*t), np.sin(2*np.pi*fm*t)
        design = np.column_stack((carrier,carrier*c,carrier*s))
        coeff, _, rank, _ = np.linalg.lstsq(design, x, rcond=None)
        estimate = coeff[0]+coeff[1]*c+coeff[2]*s
        check(rank == 3, f"{name}: reference rank")
        check(np.max(np.abs(estimate-fit)) < 2e-10, f"{name}: NumPy least squares")
        check(np.max(np.abs(np.abs(hilbert(x))-fft)) < 2e-10, f"{name}: SciPy analytic amplitude")
        check(np.max(np.abs(1+0.6*np.cos(2*np.pi*fm*t+0.3)-truth))<2e-10, f"{name}: input truth")
    return len(groups)


def scipy_boundary(table):
    """Regenerate the three independent truth/reference comparisons for every row."""
    import numpy as np
    from scipy.signal import hilbert
    with table.open() as stream:
        rows=list(csv.DictReader(stream))
    for r in rows:
        n, fs, fc, fm = int(r["n"]),float(r["fs"]),float(r["fc"]),float(r["fm"])
        pc, pm, depth = map(float, (r["pc"],r["pm"],r["m"]))
        t=np.arange(n)/fs
        truth=1+depth*np.cos(2*np.pi*fm*t+pm)
        x=truth*np.cos(2*np.pi*fc*t+pc)
        fft=np.abs(hilbert(x))
        # Use positive-frequency complex exponentials even for the negative lower line.
        components=np.exp(1j*(2*np.pi*fc*t+pc))+depth/2*np.exp(1j*(2*np.pi*(fc+fm)*t+pc+pm))
        difference=fc-fm
        line=np.abs(components+depth/2*np.exp(1j*(2*np.pi*abs(difference)*t+np.sign(difference)*(pc-pm))))
        d=int(r["drop_each_end"])
        inner=slice(d,n-d)
        for tag, one, two in [("fft_truth",fft,truth),("line_truth",line,truth),("fft_line",fft,line)]:
            for region,idx in [("all",slice(None)),("inner",inner)]:
                value=np.sqrt(np.mean((one[idx]-two[idx])**2))
                check(close(value,float(r[tag+"_"+region])), f"SciPy near-DC {tag} {region} {fs}/{n}/{fm}/{pm}")
    return len(rows)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scipy", action="store_true", help="require NumPy and SciPy cross-check")
    opts = parser.parse_args()
    records = json.loads(node("checks.js"))
    with tempfile.TemporaryDirectory() as stage:
        root = Path(stage)
        case, study = root/"case", root/"study"
        node("cli.js","case","--fm","30","--n","923","--start","37","--out",case)
        report = json.loads((case/"case.json").read_text())
        check(report["terms"][2]["signedHz"]==-10 and report["innerN"]==739 and
              report["nyquistBin"] is None and report["fit"]["rank"]==3, "cropped metadata")
        saved = (case/"waves.csv").read_bytes()
        node("cli.js","case","--out",case,success=False)
        check((case/"waves.csv").read_bytes()==saved, "existing output changed")
        node("cli.js","case","--fc","500","--fm","12","--out",root/"bad",success=False)
        check(not (root/"bad").exists(), "invalid options created output")
        priors=root/"priors"
        node("cli.js","priors","--out",priors)
        for name in ["phase.csv","trim.csv","trim-samples.csv"]:
            csv_equivalent(priors/name, HERE/"evidence/v2"/name)
        epoch=json.loads((priors/"epoch.json").read_text())
        check(epoch["amplitude_translation_rmse"]<1e-12, "large start time precision")
        shifted=root/"shifted"
        node("cli.js","case","--fm","5","--fitPc",str(0.2+math.pi/3),"--out",shifted)
        shifted_report=json.loads((shifted/"case.json").read_text())
        check(close(shifted_report["rmse"]["fit"]["all"],0.5*math.sqrt(1.18)), "CLI fit phase")
        boundary=root/"boundary"
        node("cli.js","boundary","--out",boundary)
        for name,size in [("boundary.csv",58),("paired-samples.csv",2048)]:
            check(csv_equivalent(boundary/name,HERE/"evidence/v3"/name)==size, "near-DC row count")
        check(len(ET.parse(boundary/"boundary.svg").findall(".//{*}polyline"))==6,
              "missing near-DC panel or trace")
        near=json.loads((boundary/"validation.json").read_text())
        check(near["long_max_fft_vs_line_rmse"]<1e-9, "long observation criterion")
        print("Near-DC study: 58 paired conditions and 2,048 raw observations verified.")
        node("cli.js","study","--out",study)
        case_n = csv_equivalent(study/"sweep.csv", HERE/"evidence/v1/sweep.csv")
        row_n = csv_equivalent(study/"observations.csv", HERE/"evidence/v1/observations.csv")
        check(case_n==129 and row_n==4918, "trial or observation count changed")
        for fig in [case/"waves.svg",study/"sweep.svg",study/"folded.svg"]:
            tree=ET.parse(fig)
            check(tree.getroot().tag.endswith("svg") and len(tree.findall(".//{*}polyline"))>=2, f"broken {fig}")
        check(all(row["pass"] for row in json.loads((study/"primary.json").read_text())),
              "primary falsification threshold failed")
        print(f"{len(records)} algorithm checks, {case_n} swept rows, {row_n} observations, CLI and SVG checks passed.")
        if opts.scipy:
            print(f"SciPy independently checks three error pairs over both scoring regions in {scipy_boundary(boundary/'boundary.csv')} near-DC cases.")
            print(f"SciPy Hilbert and NumPy least squares agree on {scipy_check(study/'observations.csv')} full records.")

if __name__ == "__main__":
    main()
