"""Independent hand calculations in legacy file order S11,S21,S12,S22."""
import numpy as np
from network import recover


def matrix(s11, s21, s12, s22):
    return np.array([[s11, s12], [s21, s22]], dtype=complex)


if __name__ == "__main__":
    target = matrix(0, .6, .2, 0)
    for label, left, observed, right in [
        ("matched-pads", matrix(0,.5,.5,0), matrix(0,.24,.08,0), matrix(0,.8,.8,0)),
        ("reverse-right", matrix(0,1,1,0), matrix(.012,.3,.06,-.2), matrix(-.2,.3,.5,.1)[::-1,::-1]),
    ]:
        quality = {}
        dut = recover(observed, left, right, quality)
        error = np.max(np.abs(target-dut))
        print(f"{label}: S21={dut[1,0]:.8g} S12={dut[0,1]:.8g} error={error:.3g} residual={quality['residual']:.3g}")
        if error > 1e-10:
            raise SystemExit(1)
