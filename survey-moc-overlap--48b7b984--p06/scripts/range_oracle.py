"""Verify RANGE exchange on two real survey footprints; optionally keep the intersection."""
import argparse
from importlib.metadata import version
import json
import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from astropy.io import fits
from mocpy import MOC
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
p = argparse.ArgumentParser(description=__doc__)
p.add_argument("source_directory", type=Path, nargs="?", default=Path("raw"))
p.add_argument("--keep-intersection", type=Path, help="new directory for the RANGE result")
args = p.parse_args()
names = ["P-GALEXGR6-AIS-FUV.fits", "P-SDSS9-r.fits"]
subprocess.run([sys.executable, ROOT/"scripts/fetch.py", "--check", args.source_directory], check=True)
print("MOCPy", version("mocpy"), "Astropy", version("astropy"))
with TemporaryDirectory() as tmp:
    folder = Path(tmp)
    sources = [args.source_directory/name for name in names]
    ref_a, ref_b = map(MOC.from_fits, sources)
    converted = [folder/("range-" + name) for name in names]
    for original, path in zip((ref_a, ref_b), converted):
        original.save(path)  # unchanged MOCPy options, default FITS serialization
        header = fits.getheader(path, 1)
        assert header["ORDERING"] == "RANGE"
        print(path.name, "rows", header["NAXIS2"], "nominal", header["MOCORD_S"])
    for op in ("intersection", "union", "difference"):
        expected = getattr(ref_a, op)(ref_b)
        out = folder/op
        if op == "intersection" and args.keep_intersection:
            out = args.keep_intersection
        subprocess.run([sys.executable, ROOT/"moc.py", op, *converted, "--format", "fits",
                        "--fits-encoding", "range", "--out", out], check=True, capture_output=True)
        header = fits.getheader(out/"footprint.fits", 1)
        assert header["ORDERING"] == "RANGE" and header["TFORM1"] == "K"
        reopened = MOC.from_fits(out/"footprint.fits")
        assert np.array_equal(expected.to_depth29_ranges, reopened.to_depth29_ranges)
        meta = json.loads((out/"report.json").read_text())
        assert all(x["format"] == "FITS/RANGE" for x in meta["inputs"].values())
        assert math.isclose(expected.sky_fraction, meta["areas"]["output"]["sky_fraction"],
                            rel_tol=1e-15)
        assert reopened.max_order == meta["nominal_output_order"]
        print(op, "exactly matching depth-29 ranges", len(reopened.to_depth29_ranges),
              "fraction", expected.sky_fraction, "nominal", reopened.max_order)
