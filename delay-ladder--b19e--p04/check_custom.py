"""Exercise the public CLI on both review reproductions and a registered control."""
import csv
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from scipy.linalg import expm

from model import components


def check(n, taper, custom=None):
    r, c = components(n, taper, 0) if custom is None else map(np.array, custom)
    with tempfile.TemporaryDirectory() as tmp:
        trace = Path(tmp) / "trace.csv"
        result = subprocess.run(
            [sys.executable, "-B", str(Path(__file__).with_name("ladder.py")), "case",
             "--r-ohm", ",".join(map(str, r)), "--c-pf", ",".join(map(str, c)), "--trace", str(trace)],
            check=True, text=True, capture_output=True, env=dict(os.environ, OPENBLAS_NUM_THREADS="1"))
        data = json.loads(result.stdout)
        samples = list(csv.DictReader(io.StringIO(trace.read_text())))
    # Independent reference integrates the physical node voltages as a
    # homogeneous augmented system with a constant input, avoiding residues.
    A = np.zeros((n+1, n+1))
    for i, resistance in enumerate(r):
        own = 1000 / (resistance * c[i])
        A[i, i] -= own
        if i == 0:
            A[i, -1] = own
        else:
            A[i, i-1] += own
            neighbor = 1000 / (resistance*c[i-1])
            A[i-1, i-1] -= neighbor
            A[i-1, i] += neighbor
    def exact(time):
        return expm(A * time)[n-1, -1]
    v = np.array([float(s["output_V"]) for s in samples])
    trace_error = max(abs(float(s["output_V"]) - exact(float(s["time_ns"]))) for s in samples)
    crossing_error = max(abs(exact(data[f"t{p}_ns"]) - p/100) for p in (10,50,90))
    row = dict(stages=n, taper=taper, evaluation=data["evaluation"], t50_ns=data["t50_ns"], minimum_V=float(v.min()),
               maximum_V=float(v.max()), minimum_step_V=float(np.diff(v).min()),
               max_trace_discrepancy_V=float(trace_error), max_crossing_residual_V=float(crossing_error))
    assert v.min() >= -1e-9 and v.max() <= 1+1e-9 and np.diff(v).min() >= -1e-9, row
    assert max(trace_error, crossing_error) < 1e-8, row
    return row


if __name__ == "__main__":
    print(json.dumps([check(17, 169.49821894442), check(32,12), check(8,4),
                      check(2, "near-repeated", ([1, 1e32], [1000, 1e-29]))], indent=2))
