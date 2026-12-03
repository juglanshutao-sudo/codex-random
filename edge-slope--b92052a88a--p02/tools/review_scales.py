"""Replay three reviewers' unit-change examples using the public CSV entry point."""
import argparse
import csv
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile


def collect(root):
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        cases=[("method-wide",[-1,0,1],1e200,0,1.5),
               ("method-small",[-1,0,1],1e-200,0,1.5),
               ("repeat-sites",[0,0,1,1],1e308,0,1.1),
               ("repeat-normal",[0,0,1,1],1.,0,1.1),
               ("reproduction-wide",list(range(5)),1e165,2,None),
               ("reproduction-normal",list(range(5)),1.,2,None)]
        for case,sites,scale,t,h in cases:
            path=tmp/"input.csv"
            with path.open("w",newline="") as f:
                writer=csv.writer(f)
                writer.writerow(("x","y"))
                writer.writerows((s*scale,s*scale) for s in sites)
            rule=["--k","5"] if h is None else ["--radius",str(h*scale)]
            out=subprocess.run([sys.executable,"-B",str(root/"edge_slope.py"),"fit",str(path),
                                "--target",str(t*scale),"--sigma",str(scale),*rule],
                               text=True,capture_output=True,check=True)
            for method in json.loads(out.stdout)["methods"]:
                expected_sd=1. if case.startswith("repeat") else 1/math.sqrt(2)
                if case.startswith("repeat") and method["method"]=="local-2":
                    correct=method["status"]=="unavailable"
                else:
                    correct=(method["status"]=="ok" and math.isclose(method["slope"],1.,rel_tol=1e-10)
                             and math.isclose(method["nominal_sd"],expected_sd,rel_tol=1e-10))
                rows.append(dict(case=case,method=method["method"],status=method["status"],
                                 slope=method.get("slope"),gain=method.get("gain"),
                                 nominal_sd=method.get("nominal_sd"),replay_pass=correct))
    return rows


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=Path(__file__).resolve().parents[1])
    args=parser.parse_args()
    rows=collect(args.root)
    writer=csv.DictWriter(sys.stdout,fieldnames=list(rows[0]),lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
