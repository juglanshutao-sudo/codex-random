"""Pilot stage, isolated seed. Verify pairing, finite errors and negative control."""
import csv
from pathlib import Path

import numpy as np

from quadrature import SCHEMES, sample_rows

if __name__ == "__main__":
    rows = [r for i in range(8) for r in sample_rows(427103, i, [7, 10], 10)]
    assert all(np.isfinite(r[k]) for r in rows for k in SCHEMES)
    assert all(r["early"] == r["reverse"] for r in rows if r["case"] == "equal")
    assert any(r["early"] != r["reverse"] for r in rows if r["case"] == "product")
    path = Path(__file__).parent / "evidence/pilot.csv"
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Pilot passed: {len(rows)} rows across 8 isolated scrambles")
