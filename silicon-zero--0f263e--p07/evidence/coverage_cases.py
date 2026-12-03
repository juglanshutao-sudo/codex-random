"""Reproduce the domain review's checks with actual NIST peak centers."""
import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
with (ROOT/"examples/640f_observed.csv").open() as f:
    source = list(csv.DictReader(f))
lo, hi = source[0], source[-1]
shifted = dict(hi, observed_2theta_deg=float(hi["observed_2theta_deg"])+.600)
cases = [("two NIST peaks", [lo,hi], 0, 2),
         ("manufactured high leverage", [lo,dict(lo,id="111-copy"),shifted], 2, 3),
         ("measured full range", source, 11, 11),
         ("one radius only", [lo,dict(lo,id="111-copy")], 0, 2)]
for label, peaks, tested,total in cases:
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        with (folder/"case.csv").open("w",newline="") as f:
            w=csv.DictWriter(f,fieldnames=lo.keys())
            w.writeheader()
            w.writerows(peaks)
        cmd=[sys.executable,str(ROOT/"silicon_zero.py"),str(ROOT/"examples/640f.json"),
             str(folder/"case.csv"),"--out",str(folder/"out")]
        run=subprocess.run(cmd,capture_output=True,text=True,check=True)
        report=json.loads((folder/"out/report.json").read_text())
        coverage=report["loo_coverage"]
        assert (coverage["tested"],coverage["total"]) == (tested,total)
        assert f"tests {tested}/{total}" in run.stdout
        assert ("Flagged among tested peaks" in run.stdout) == bool(tested)
        assert f"tested {tested}/{total}" in (folder/"out/residuals.svg").read_text()
        if tested == 2:
            assert coverage["untested"] == [{"id":"533","reason":"remaining-design-rank-deficient"}]
        print(label, report["status"], json.dumps(coverage), sep=" | ")
