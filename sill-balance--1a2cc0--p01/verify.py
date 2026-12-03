"""Numerical invariants and scientific claims; run from project root."""
import csv
import tempfile
from pathlib import Path
import subprocess
import sys

import numpy as np

from run import benchmark, ritter_average
from water import DEFAULT, G, LENGTH, SCHEMES, coordinates, evolve, initial, rates


def main():
    rows = list(csv.DictReader(open("evidence/matrix.csv", encoding="utf-8")))
    assert len(rows) == 210
    assert len({(r["method"],r["cells"],r["amplitude"],r["bed"],r["height"]) for r in rows}) == 210
    assert all(float(r["mass_drift"]) < 1e-10 and float(r["min_h"]) >= 0 for r in rows)
    assert max(float(r["blank_peak_q"]) for r in rows if r["method"] == "hydrostatic") < 1e-11
    get = lambda bed, height, n, amp: next(r for r in rows if r["method"] == "centered" and r["bed"] == bed
                                         and float(r["height"]) == height and int(r["cells"]) == n and float(r["amplitude"]) == amp)
    assert float(get("flat", 0, 64, 0)["background"]) == 0
    assert get("step", .45, 64, .001)["above_floor"] == "False"
    b32, b128 = (float(get("step", .8, n, 0)["background"]) for n in (32, 128))
    assert b128 > b32 / 2
    for n in (8, 32):
        h, q, z = np.ones(n), np.zeros(n), np.zeros(n)
        for method in SCHEMES:
            dh, dq, speed = rates(z, h, q, method)
            assert np.all(dh == 0) and np.all(dq == 0) and np.isclose(speed, np.sqrt(G))
            res = evolve(z, q, q, .25, method)
            assert np.all(res.h == 0) and np.all(res.q == 0)
    bed, h, q = initial(DEFAULT)
    for method in SCHEMES:
        original = evolve(bed, h, q, .55, method)
        mirrored = evolve(bed[::-1], h[::-1], -q[::-1], .55, method)
        assert np.allclose(original.h, mirrored.h[::-1], atol=2e-13, rtol=0)
        assert np.allclose(original.q, -mirrored.q[::-1], atol=2e-13, rtol=0)
    for n in (32, 64, 128, 256):
        exact = ritter_average(n)
        assert abs(exact.sum()*LENGTH/n - LENGTH/2) < 2e-14
    ritter = benchmark()
    for method in SCHEMES:
        errors = [r["depth_mean_abs"] for r in ritter if r["method"] == method]
        assert all(a>b for a,b in zip(errors,errors[1:]))
    for n in (32,64):
        z = np.zeros(n)
        h = (coordinates(n) < LENGTH/2).astype(float)
        c, w = [evolve(z, h, z, .42, s) for s in SCHEMES[:2]]
        assert np.array_equal(c.h, w.h) and np.array_equal(c.q, w.q)
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        (d / "bad.json").write_text('{"cells":-1}')
        fail = subprocess.run([sys.executable, "-B", "run.py", "case", str(d/"bad.json"),
                               "--out", str(d/"out")], capture_output=True)
        assert fail.returncode == 2 and b"case needs" in fail.stderr
    print("PASS: sweep cardinality, H1/H2/H3, walls and mirror symmetry, dry equilibrium, flat-bed equivalence, analytic cell means, Ritter refinement, invalid case")


if __name__ == "__main__":
    main()
