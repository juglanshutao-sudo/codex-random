#!/bin/sh
# Run from the project root. Keep the CSVs to inspect them in a spreadsheet.
set -eu
sample=samples/kplr008644288-2009131105131_llc.fits
python hduatlas.py inspect "$sample"
python hduatlas.py pixel "$sample" APERTURE 5 4
python hduatlas.py inspect "$sample" --json > evidence/kepler-hdus.json
python hduatlas.py cutout "$sample" APERTURE 4 3 7 5 > evidence/aperture.csv
python hduatlas.py cutout samples/calibration.fits 0 1 1 3 2 > evidence/calibration.csv
cat evidence/calibration.csv
python - <<'PY'
import csv
from pathlib import Path
with Path("evidence/aperture.csv").open() as f:
    rows = list(csv.DictReader(f))
selected = [(int(r["x"]), int(r["y"])) for r in rows if int(r["physical"]) & 2]
assert selected == [(5,4),(6,4),(7,4),(5,5),(6,5),(7,5)]
print("Optimal-aperture pixels in exported 4..7 by 3..5 window:", selected)
PY
