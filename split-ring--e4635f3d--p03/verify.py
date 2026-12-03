"""Compare the weighted real transform with a direct full-FFT oracle; audit stored results."""
import csv
import json
from pathlib import Path
import sys

import numpy as np
from split_ring import Rings, METHODS, THRESHOLD, first_crossing, wilson, make_target


def oracle(a, b):
    n = len(a)
    x = np.fft.fftfreq(n) * n
    radius = np.hypot(x[:, None], x)
    fa, fb = np.fft.fft2(a), np.fft.fft2(b)
    out = []
    for i in range(n//2):
        mask = (i-.5 <= radius) & (radius < i+.5)
        u, v = fa[mask], fb[mask]
        norm = np.linalg.norm(u)*np.linalg.norm(v)
        out.append(np.vdot(u, v).real/norm if norm else np.nan)
    return out


def unit():
    rng = np.random.default_rng(109)
    for n in (32, 128):
        rings = Rings(n)
        a, b = rng.normal(size=(2, n, n))
        np.testing.assert_allclose(oracle(a,b), rings.frc(np.fft.rfft2(a), np.fft.rfft2(b)), atol=1e-13)
        zero = np.zeros_like(a)
        assert np.isnan(rings.frc(np.fft.rfft2(zero), np.fft.rfft2(b))).all()
        k = 3*n//8
        stripe = np.tile(np.cos(2*np.pi*k*np.arange(n)/n), (n, 1))
        for s in (0, 2, 4, 8):
            shifted = np.roll(stripe, -s, axis=1)
            actual = oracle(stripe, shifted)[k]
            assert abs(actual-np.cos(2*np.pi*k*s/n)) < 1e-12
        target = make_target(rings, n//5, 13)
        spec = np.fft.rfft2(target)
        assert np.sum(np.abs(spec[rings.radius>n//5])**2) / np.sum(np.abs(spec)**2) < 1e-25
    assert np.isnan(first_crossing(np.ones(12)))
    assert np.isnan(first_crossing(np.zeros(12)))
    assert np.isnan(first_crossing(np.array([0,1,.8,.1,.1,np.nan,.1])))
    assert 2 < first_crossing(np.array([0,1,.8,.1,.1,.1,.9])) < 3
    assert wilson(0,0) == (None,None)
    print("PASS independent full FFT, target cutoff, phase law, zero power, crossing and censoring")


def audit(path):
    m = json.loads((path/"manifest.json").read_text())
    with (path/"summary.csv").open() as f:
        summary = {(r["cell"], r["method"]):r for r in csv.DictReader(f)}
    ncurves = 0
    for c in m["cells"]:
        n = c["size"]
        with np.load(path/c["cell"]) as raw:
            a, power = raw["frc"], raw["truth_power"]
            assert a.shape == (m["config"]["trials"], 4, n//2)
            assert not np.isinf(a).any()
            assert np.all(np.abs(a[np.isfinite(a)]) < 1.00001)
            assert power[c["stripe_ring"]] < 1e-26
            if c["flat"]:
                assert not power.any()
            for j, method in enumerate(METHODS):
                row = summary[c["cell"],method]
                stripe = a[:,j,c["stripe_ring"]]
                assert (stripe > THRESHOLD).sum() == int(row["hits"])
                assert np.isfinite(stripe).sum() == int(row["valid"])
                valid = stripe[np.isfinite(stripe)]
                assert len(stripe) == int(row["trials"])
                assert len(stripe) - len(valid) == int(row["undefined"])
                bounds = wilson(int(row["hits"]), len(valid))
                for key, expected in zip(("wilson_low", "wilson_high"), bounds):
                    if expected is None:
                        assert row[key] == ""
                    else:
                        np.testing.assert_allclose(float(row[key]), expected)
                if len(valid):
                    np.testing.assert_allclose(float(row["mean_frc"]), valid.mean(dtype=float), atol=4e-8)
                else:
                    assert row["mean_frc"] == ""
                check = np.array([first_crossing(v) for v in a[:, j, :]])
                crossed = check[np.isfinite(check)]
                assert len(check) - len(crossed) == int(row["no_crossing"])
                if len(crossed):
                    np.testing.assert_allclose(float(row["median_crossing_ring"]), np.median(crossed), atol=2e-5)
                else:
                    assert row["median_crossing_ring"] == ""
                np.testing.assert_allclose(raw["crossing"][:,j], check, atol=2e-5, equal_nan=True)
            ncurves += a.shape[0]*a.shape[1]
    c = next(c for c in m["cells"] if not c["flat"] and
             [c["size"],c["dose"],c["amplitude"]] == m["config"]["primary"])
    with np.load(path/"exposure.npz") as ims, np.load(path/c["cell"]) as raw:
        vals = [oracle(ims["split_a"], ims["split_b"])]
        vals += [oracle(ims["independent_a"], b) for b in ims["registered_b"]]
        np.testing.assert_allclose(raw["frc"][0], vals, atol=4e-8, equal_nan=True)
    print(f"PASS {len(m['cells'])} cells / {ncurves} trial curves; example counts match full FFT")


if __name__ == "__main__":
    unit()
    if len(sys.argv) > 1:
        audit(Path(sys.argv[1]))
