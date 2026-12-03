"""Run from the frozen project's root. Reads only inputs, writes to a temporary directory."""
import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path

def cli(*args):
    return subprocess.check_output([sys.executable, "-B", *map(str, args)], text=True).strip()

def load(path):
    return json.loads(path.read_text())

from math import isclose, erfc, exp, sqrt, pi

with tempfile.TemporaryDirectory() as scratch:
    work=Path(scratch)
    for case,angles,values,sigma in [
        ("below", [0,45,90,135], [40.975,24.025,10.975,24.025],1),
        ("above", [0,45,90,135], [40.99,24.01,10.99,24.01],1),
        ("zero-sigma", [0,45,90,135], [42,23,12,23],0),
        ("rank-one", [23]*4, [15,15,17,13],1)]:
        src=work/f"{case}.csv"
        with src.open("w",newline="") as stream:
            w=csv.writer(stream); w.writerow(["angle_deg","intensity"]); w.writerows(zip(angles,values))
        s=json.loads(cli("analyzer.py","fit",src,"--sigma",sigma))
        m=s["model_fit"]
        print(case,m,s["polarization_ellipse"])
        assert m["status"]=={"below":"compatible","above":"lack_of_fit","zero-sigma":"exact_inconsistent","rank-one":"lack_of_fit"}[case]
        if case=="rank-one":
            assert m["residual_df"]==3 and isclose(m["p_value"],erfc(2)+4*exp(-4)/sqrt(pi),abs_tol=1e-13)
            assert s["polarization_ellipse"] is None
        elif sigma>0:
            assert isclose(m["p_value"],erfc(sqrt(m["chi_square"]/2)),abs_tol=1e-13)
    for sigma in (0,1):
        s=json.loads(cli("analyzer.py","fit","reviews/repro-misfit.csv","--sigma",sigma))
        print("V1",sigma,s["model_fit"],s["polarization_ellipse"]["axis_interval"])
        assert s["model_fit"]["status"]==("lack_of_fit" if sigma else "exact_inconsistent")
