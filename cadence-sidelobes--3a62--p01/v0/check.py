"""Scalar known-answer experiment, independent of the V1 FFT implementation."""
import cmath
import json
import math
from pathlib import Path

import numpy as np


def main():
    inp = json.loads(Path(__file__).with_name("input.json").read_text())
    regular = inp["regular_ticks"]
    irregular = np.asarray(inp["irregular_ticks"])
    f0 = inp["injected_frequency"]
    y = 2.0 + np.cos(2 * np.pi * f0 * irregular + 0.37)
    residuals = {}
    for f in inp["test_frequencies"]:
        phase = 2 * np.pi * f * irregular
        X = np.column_stack((np.ones(len(y)), np.sin(phase), np.cos(phase)))
        fit = X @ np.linalg.lstsq(X, y, rcond=None)[0]
        residuals[f] = float(np.sum((y - fit)**2))
    window = [abs(sum(cmath.exp(-2j*math.pi*f*t) for t in regular)/len(regular))**2
              for f in inp["window_frequencies"]]
    recovered = min(residuals, key=residuals.get)
    assert np.allclose(window, [1, 0, 1], atol=1e-15) and recovered == f0
    print(json.dumps({"normalized_window_power": window, "squared_residuals": residuals,
                      "recovered_frequency": recovered}, indent=2))


if __name__ == "__main__":
    main()
