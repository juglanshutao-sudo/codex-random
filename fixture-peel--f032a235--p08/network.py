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


def recover(measured, left, right, diagnostics, floor=1e-12, max_cond=1e8, max_residual=1e-9):
    """Inputs run left→right. Raise PointError on an untrustworthy point."""
    with np.errstate(divide="raise", over="raise", invalid="raise", under="ignore"):
        fixtures = []
        for name, s in (("left", left), ("right", right)):
            t = chain(s, name, floor)
            cond = np.linalg.cond(t)
            if np.isfinite(cond):
                diagnostics[f"{name}_cond"] = float(cond)
            if not np.isfinite(cond) or cond > max_cond:
                raise PointError(f"{name}: fixture condition {cond:.5g} exceeds {max_cond:g}")
            fixtures.append(t)
        lmat, rmat = fixtures
        mid = np.linalg.solve(lmat, chain(measured, "measured", floor))
        t = np.linalg.solve(rmat.T, mid.T).T
        if t[0, 0] == 0:
            raise PointError("DUT chain conversion has zero pivot")
        s21 = 1/t[0, 0]
        s11, s22 = t[1, 0]*s21, -t[0, 1]*s21
        dut = np.array([[s11, t[1, 1]-s11*t[0, 1]], [s21, s22]])
        rebuilt = cascade(cascade(left, dut), right)
        residual = float(np.max(np.abs(rebuilt-measured)))
        if not np.isfinite(residual) or not np.all(np.isfinite(dut)):
            raise PointError("non-finite DUT or reconstruction")
        diagnostics["residual"] = residual
        if residual > max_residual:
            raise PointError(f"reconstruction residual {residual:.5g} exceeds {max_residual:g}")
        return dut
