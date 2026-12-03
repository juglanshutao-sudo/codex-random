"""Replay the reviewer's near-ring and compare V1 measurements from a chosen frozen tree."""
import argparse
import csv
import hashlib
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ordination import analyze, read_csv, stress
import numpy as np


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frozen", type=Path, help="optional V1 project checkout for byte/field comparison")
    args = parser.parse_args()
    if args.frozen:
        with (args.frozen / "data/grid.csv").open() as f:
            old = list(csv.DictReader(f))
        with (ROOT / "data/grid.csv").open() as f:
            new = list(csv.DictReader(f))
        assert len(old) == len(new) == 640
        for before, after in zip(old, new):
            assert all(after[key] == value for key, value in before.items())
        print("unchanged V1 grid cells", len(old) * len(old[0]))
        fixed = (args.frozen / "data/matrices.json").read_bytes()
        assert fixed == (ROOT / "data/matrices.json").read_bytes()
        print("unchanged input SHA-256", hashlib.sha256(fixed).hexdigest())
    labels, cycle = read_csv(ROOT / "data/cycle.csv")
    r = analyze(labels, cycle)
    for method in ("positive", "lingoes"):
        m = r[method]
        observed = [m["map_stress_raw"], m["map_stress_corrected"]]
        fit = np.array(m["map_distance"])
        expected = [stress(np.array(r[key]), fit) for key in ("raw_distance", "target_distance")]
        np.testing.assert_allclose(observed, expected, atol=1e-12)
        print("cycle", method, "relative to D and D-prime", *observed)
    cycle[0,3] = cycle[3,0] = 1.0000000003
    for tol in (0., 1e-12, 1e-10, 1e-8):
        r = analyze(labels, cycle, k=3, neighbor_tol=tol)
        counts = r["lingoes"]["neighbor_counts"]
        print("near cycle", tol, list(counts.values()), "target reconstruction stress", r["lingoes"]["full_stress_corrected"])
        if tol in (1e-12, 1e-10):
            expected = [2, 4, 2] if tol == 1e-10 else [4, 4, 4]
            assert list(counts.values()) == expected
    labels, tetra = read_csv(ROOT / "data/tetrahedron.csv")
    for method in ("positive", "lingoes"):
        assert list(analyze(labels, tetra)[method]["neighbor_counts"].values()) == [4, None, None]
    print("tetrahedron: both map-dependent counts null")


if __name__ == "__main__":
    main()
