"""Equal-real-impedance power waves; arrays use the usual matrix Sij indices."""
import numpy as np


class PointError(ValueError):
    """The supplied network cannot be reliably separated at one frequency."""


def chain(s, label, floor):
    # [a1, b1] = T [b2, a2]
    s11, s12, s21, s22 = s.flat
    if abs(s21) <= floor:
        raise PointError(f"{label}: |S21|={abs(s21):.5g} <= {floor:g}")
    return np.array([[1, -s22], [s11, s21*s12-s11*s22]]) / s21


def cascade(a, b):
    """Connect through the two internal scattering waves for a residual check."""
    den = 1 - a[1, 1]*b[0, 0]
    if den == 0:
        raise PointError("singular internal wave feedback during reconstruction")
    return np.array([
        [a[0, 0]+a[0, 1]*b[0, 0]*a[1, 0]/den, a[0, 1]*b[0, 1]/den],
        [b[1, 0]*a[1, 0]/den, b[1, 1]+b[1, 0]*a[1, 1]*b[0, 1]/den],
    ])


def recover(measured, left, right, diagnostics, floor=1e-12, max_cond=1e8, max_residual=1e-9, max_noise_gain=None):
    """Inputs run left→right. Raise PointError on an untrustworthy point."""
    with np.errstate(divide="raise", over="raise", invalid="raise", under="ignore"):
        diagnostics["method"] = "internal-waves"
        for name, s in (("left", left), ("right", right)):
            t = chain(s, name, floor)
            if abs(s[0,1]) <= floor:
                raise PointError(f"{name}: reverse transmission below floor")
            cond = float(np.linalg.cond(t))
            if np.isfinite(cond):
                diagnostics[f"{name}_cond"] = cond
            if not np.isfinite(cond) or cond > max_cond:
                raise PointError(f"{name}: fixture condition {cond:.5g} exceeds {max_cond:g}")
        # Each column is one external unit excitation. At the DUT, A is the
        # incident wave and B the outgoing wave. Solve B = S_dut A.
        outward = np.array([left[0,1], right[1,0]])
        inward = np.array([left[1,0], right[0,1]])
        reflection = np.array([left[1,1], right[0,0]])
        b = (measured - np.diag([left[0,0],right[1,1]])) / outward[:, None]
        a = np.diag(inward) + reflection[:, None] * b
        cond = float(np.linalg.cond(a))
        if np.isfinite(cond):
            diagnostics["excitation_cond"] = cond
        if not np.isfinite(cond) or cond > max_cond:
            raise PointError(f"internal excitation condition {cond:.5g} exceeds {max_cond:g}")
        dut = np.linalg.solve(a.T, b.T).T
        rebuilt = cascade(cascade(left, dut), right)
        residual = float(np.max(np.abs(rebuilt-measured)))
        if not np.isfinite(residual) or not np.all(np.isfinite(dut)):
            raise PointError("non-finite DUT or reconstruction")
        diagnostics["residual"] = residual
        if residual > max_residual:
            raise PointError(f"reconstruction residual {residual:.5g} exceeds {max_residual:g}")
        # dD = (I - D R) O^-1 dM A^-1. This product of spectral
        # norms is the induced first-order gain under Frobenius norms.
        response = (np.eye(2) - dut * reflection) / outward
        gain = float(np.linalg.norm(response,2) / np.linalg.svd(a,compute_uv=False)[-1])
        if not np.isfinite(gain):
            raise PointError("non-finite measurement noise gain")
        diagnostics["noise_gain"] = gain
        if max_noise_gain is not None and gain > max_noise_gain:
            raise PointError(f"measurement noise gain {gain:.5g} exceeds {max_noise_gain:g}")
        return dut
