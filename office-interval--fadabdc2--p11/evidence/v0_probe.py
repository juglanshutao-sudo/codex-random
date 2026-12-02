"""Read real sensor rows and find the best fit-only light threshold by exhaustive search."""
import csv
import io
import json
import zipfile
from pathlib import Path
import numpy as np

root = Path(__file__).resolve().parents[1]
with zipfile.ZipFile(root / "data/occupancy.zip") as archive:
    rows = []
    for name in ("datatest.txt", "datatraining.txt"):
        reader = csv.reader(io.TextIOWrapper(archive.open(name)))
        next(reader)
        rows.extend((row[1], float(row[4]), int(row[-1])) for row in reader)
fits = [r for r in rows if r[0][:10] < "2015-02-08"]
cal = [r for r in rows if r[0][:10] >= "2015-02-09"]
lux, target = np.array([r[1:] for r in fits]).T
thresholds = np.r_[np.unique(lux), np.nextafter(lux.max(), np.inf)]
def berror(t):
    return ((lux[target == 1] < t).mean() + (lux[target == 0] >= t).mean()) / 2
winner = min(thresholds, key=berror)
print(json.dumps({"fit_rows": len(fits), "cal_rows": len(cal), "purged": len(rows)-len(fits)-len(cal),
                  "light_threshold_lux": float(winner), "fit_balanced_error": berror(winner),
                  "cal_errors": int(sum((r[1] >= winner) != r[2] for r in cal))}, indent=2))
