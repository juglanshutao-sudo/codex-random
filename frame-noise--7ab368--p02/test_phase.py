"""Dense pseudoinverse control, using explicit inverse Fourier impulse rows as inputs."""
from pathlib import Path
import json
import numpy as np

from frame_noise import window
from phase_scan import run, scan


def check_phase(matrix):
    n, length, hop, floor = 30, 7, 5, 0.13
    measured = scan(n, length, hop, floor, 193)
    b = np.linalg.pinv(matrix(n, window(length, floor), hop))
    f = np.fft.fft(np.eye(length), norm="ortho", axis=0)
    # Use all identical frame multipliers, independent of scan's randomized phases.
    for row in measured["offsets"]:
        coeff = np.tile(f[:, row["offset"]], n//hop) / np.sqrt(n//hop)
        np.testing.assert_allclose(np.linalg.norm(b@coeff), row["measured_gain"], rtol=1e-11)
    root = Path(__file__).resolve().parent
    result = run(json.loads((root/"examples/registered.json").read_text()))
    saved = json.loads((root/"evidence/phase-scan.json").read_text())
    assert result["passed"] and len(result["cases"]) == 12
    for actual, expected in zip(result["cases"], saved["cases"], strict=True):
        for key in actual.keys() - {"offsets"}:
            if type(actual[key]) is float:
                np.testing.assert_allclose(actual[key], expected[key], rtol=1e-10)
            else:
                assert actual[key] == expected[key]
        assert len(actual.get("offsets", [])) == len(expected.get("offsets", []))
        for row, old in zip(actual.get("offsets", []), expected.get("offsets", []), strict=True):
            for key in row:
                np.testing.assert_allclose(row[key], old[key], rtol=1e-10, atol=1e-12)
    print("352 coherent phase ramps reproduced; 7 nondividing window/hop controls via dense pseudoinverse")


if __name__ == "__main__":
    from verify import matrix
    check_phase(matrix)
