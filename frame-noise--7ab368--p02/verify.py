"""Independent small-matrix oracle + registered end-to-end replay. No network access."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np

from frame_noise import PeriodicSTFT, read_design, run, window

ROOT = Path(__file__).resolve().parent


def matrix(n, w, h):
    """Build the DFT entries directly, independent of FFT and fold/slice indexing."""
    rows = []
    for start in range(0, n, h):
        for k in range(len(w)):
            offsets = (np.arange(n) - start) % n
            used = offsets < len(w)
            row = np.zeros(n, complex)
            j = offsets[used]
            row[used] = w[j]*np.exp(-2j*np.pi*k*j/len(w))/np.sqrt(len(w))
            rows.append(row)
    return np.stack(rows)


def oracle():
    rng = np.random.default_rng(105)
    largest = 0.
    for h in [3, 4, 6, 8, 12]:
        for floor in [None, 0, .01]:
            n, length = 24, 8
            w = window(length, floor)
            frame = PeriodicSTFT(n, w, h)
            a = matrix(n, w, h)
            x = rng.normal(size=n) + 1j*rng.normal(size=n)
            np.testing.assert_allclose(frame.analysis(x).ravel(), a@x, atol=1e-12)
            gram = a.conj().T@a
            np.testing.assert_allclose(gram, np.diag(frame.d), atol=1e-12)
            if min(frame.d) == 0:
                assert np.linalg.matrix_rank(a) < n
                assert np.linalg.norm(a[:, np.argmin(frame.d)]) == 0.
                continue
            s = np.linalg.svd(a, compute_uv=False)
            np.testing.assert_allclose(s**2, np.sort(frame.d)[::-1], rtol=1e-9)
            z = rng.normal(size=a.shape[0]) + 1j*rng.normal(size=a.shape[0])
            b = np.linalg.pinv(a)
            expected = b@z
            diff = np.linalg.norm(frame.inverse(z.reshape(frame.indices.shape))-expected)
            largest = max(largest, diff/np.linalg.norm(expected))
            assert largest <= 1e-9
            np.testing.assert_allclose(np.linalg.norm(b, 'fro')**2, sum(1/frame.d), rtol=1e-9)
    print(f"15 independent dense DFT controls, max pseudoinverse relative discrepancy {largest:.3g}")


def main():
    from test_boundaries import check
    check()
    oracle()
    from test_phase import check_phase
    check_phase(matrix)
    design = json.loads((ROOT/"examples/registered.json").read_text())
    replay = run(design)
    assert replay["passed"] and sum(r["status"] == "singular" for r in replay["cases"]) == 1
    saved = json.loads((ROOT/"evidence/main.json").read_text())
    for row, stored in zip(replay["cases"], saved["cases"], strict=True):
        assert set(row) == set(stored)
        for field, value in row.items():
            if isinstance(value, (list, float)):
                np.testing.assert_allclose(value, stored[field], rtol=1e-10, atol=1e-13)
            else:
                assert value == stored[field]
    for key, bad in [("hops", [7]), ("samples", True), ("trials", 1), ("hann_floors", [float("nan")])]:
        config = copy.deepcopy(design)
        config[key] = bad
        try:
            read_design(config)
        except ValueError:
            pass
        else:
            raise AssertionError(f"accepted invalid {key}")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/"design.json"
        out = Path(tmp)/"result.json"
        path.write_text("{}")
        out.write_text("old result")
        failed = subprocess.run([sys.executable, ROOT/"frame_noise.py", path, "--output", out],
                                capture_output=True, check=False)
        assert failed.returncode == 2 and out.read_text() == "old result"
    print("12 registered cases reproduced, 11000 raw trial energies checked; rejected invalid inputs")


if __name__ == "__main__":
    main()
