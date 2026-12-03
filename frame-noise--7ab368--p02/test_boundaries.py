"""Review regressions for measured weak coverage and fixed-output numeric limits."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

from frame_noise import run_case


def design(floor):
    return dict(samples=4, length=4, hops=[4], hann_floors=[floor], trials=10, seed=3)


def check():
    zero = run_case(design(0), 4, 0.)
    assert zero["status"] == "singular" and zero["null_coeff_norm"] == 0 and zero["passed"]
    row = run_case(design(1e-80), 4, 1e-80)
    energies = np.array(row["white_squared_trials"])
    scale = energies.max()
    expected = (energies/scale).std(ddof=1) / np.sqrt(len(energies)) * scale
    assert row["status"] == "invertible" and np.isclose(row["white_squared_se"], expected, rtol=1e-13)
    print("1e-80:", row["white_squared_se"], "clean error:", row["clean_relative_error"], "passed:", row["passed"])
    with TemporaryDirectory() as temporary:
        here = Path(temporary)
        for floor in (1e-155, 1e-180, 1e-200, 1e-210):
            src = here/"design.json"
            dst = here/"result.json"
            src.write_text(json.dumps(design(floor)))
            dst.write_text("prior")
            call = subprocess.run([sys.executable, Path(__file__).with_name("frame_noise.py"), src, "--output", dst],
                                  text=True, capture_output=True)
            assert call.returncode == 2 and "numerical range" in call.stderr, call
            assert dst.read_text() == "prior"
            print(floor, call.stderr.strip())


if __name__ == "__main__":
    check()
