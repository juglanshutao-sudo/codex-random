"""Rebuild outputs through the CLI, verify saved raw events, and audit the analytic oracle."""
import csv
from pathlib import Path
import subprocess
import sys
import tempfile
from statistics import NormalDist

import numpy as np


def verify():
    root = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory() as directory:
        subprocess.run([sys.executable, '-B', str(root/'compass.py'), 'run', '--out', directory], check=True)
        for filename in ('report.md', 'summary.csv'):
            assert (Path(directory)/filename).read_bytes() == (root/'results'/filename).read_bytes()
        with np.load(Path(directory)/'raw.npz') as rerun, np.load(root/'results/raw.npz') as packed:
            for field in ('draws', 'outcomes'):
                np.testing.assert_array_equal(rerun[field], packed[field])
            u, v = packed['draws'].T
            codes = packed['outcomes']
        with (root/'results/summary.csv').open() as f:
            rows = list(csv.DictReader(f))
        assert codes.shape == (27, 8192) and u.shape == (8192,)
        z = NormalDist().inv_cdf(.975)
        for row, cell in zip(rows, codes, strict=True):
            d, r, corr = (float(row[k]) for k in ('d', 'ratio', 'corr'))
            # Under the true ratio, means cancel. Reconstruct the unit pivot from raw latent draws.
            residual = ((corr-r)*u + np.sqrt(1-corr*corr)*v)/np.sqrt(1+r*r-2*corr*r)
            np.testing.assert_array_equal((cell & 8) != 0, np.abs(residual) <= z)
            np.testing.assert_array_equal((cell & 7) == 0, np.abs(d+u) > z)
            assert np.mean((cell & 16) != 0) == float(row['delta_coverage'])
    print("27 cells × 8192 membership and boundedness checks passed. Saved summaries and raw arrays reproduced.")


if __name__ == '__main__':
    verify()
