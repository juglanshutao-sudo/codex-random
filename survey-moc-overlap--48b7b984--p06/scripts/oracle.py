"""End-to-end independent footprint checks against CDS MOCPy."""
import argparse
from importlib.metadata import version
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
from mocpy import MOC

ROOT = Path(__file__).resolve().parents[1]
p = argparse.ArgumentParser(description=__doc__)
p.add_argument("source_directory", type=Path, nargs="?", default=Path("raw"))
args = p.parse_args()
a, b = [args.source_directory/x for x in ("P-GALEXGR6-AIS-FUV.fits", "P-SDSS9-r.fits")]
print("mocpy", version("mocpy"), "astropy", version("astropy"), flush=True)
subprocess.run([sys.executable, ROOT/"scripts/fetch.py", "--check", args.source_directory], check=True)
a_ref, b_ref = MOC.from_fits(a), MOC.from_fits(b)
print("decoded reference max_order", a_ref.max_order, b_ref.max_order, flush=True)
with tempfile.TemporaryDirectory() as tmp:
    for op in ("intersection", "union", "difference"):
        answer = getattr(a_ref, op)(b_ref)
        out = Path(tmp)/op
        subprocess.run([sys.executable, ROOT/"moc.py", op, a, b, "--format", "both", "--out", out],
                       check=True, capture_output=True)
        report = json.loads((out/"report.json").read_text())
        for name, fmt in (("footprint.moc", "ascii"), ("footprint.fits", "fits")):
            decoded = MOC.load(out/name, format=fmt)
            assert decoded.to_depth29_ranges.tolist() == answer.to_depth29_ranges.tolist()
            assert int(decoded.max_order) == report["nominal_output_order"]
        area = report["areas"]["output"]
        assert math.isclose(area["sky_fraction"], answer.sky_fraction, rel_tol=1e-15)
        print(op, "range-for-range MATCH (ASCII,FITS)", len(answer.to_depth29_ranges),
              "fraction", answer.sky_fraction, "deg2", area["square_degrees"])
        if op == "difference":
            assert answer.intersection(b_ref).empty()
