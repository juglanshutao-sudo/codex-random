"""Scalar von Mises truss under symmetric vertical apex motion."""
from dataclasses import dataclass
from math import expm1, hypot, isfinite, log1p, sqrt

TOL = 1e-11
POSITION_RADIUS = 1e-8


@dataclass(frozen=True)
class Arch:
    rise_span: float

    def __post_init__(self):
        if not 0.005 <= self.rise_span <= 0.25:
            raise ValueError("rise/span must be between 0.005 and 0.25")

    @property
    def r(self):
        return 2 * self.rise_span

    def load(self, x):
        r = self.r
        y = r * (1 - x)
        length = hypot(1, y)
        rest = hypot(1, r)
        # Rationalized (1/L - 1/L0) avoids loss of significance at x=0,2.
        return 2 * (1 - x) * x * (2 - x) / (length * rest * (length + rest))

    def tangent(self, x):
        r = self.r
        y = r * (1 - x)
        # (L^3/L0 - 1)/L^3 expressed via log1p and expm1.
        return 2 * expm1(1.5 * log1p(y*y) - 0.5 * log1p(r*r)) / (r*r * hypot(1, y)**3)

    @property
    def peak_x(self):
        return 1 - sqrt(expm1(log1p(self.r**2) / 3)) / self.r

    def segment(self, x, target=None):
        for name, fold in [("peak", self.peak_x), ("trough", 2-self.peak_x)]:
            if target == self.load(fold) and abs(x-fold) < 1e-5:
                return name
        if x < self.peak_x:
            return "upper"
        if x > 2 - self.peak_x:
            return "inverted"
        return "softening"


def newton(arch, target, initial, limit=40):
    x = initial
    for iteration in range(limit + 1):
        equation = arch.load(x) - target
        if abs(equation) <= TOL:
            peak, trough = arch.peak_x, 2 - arch.peak_x
            peak_load, trough_load = arch.load(peak), arch.load(trough)
            if ((x <= trough and target > peak_load)
                    or (x >= peak and target < trough_load)):
                status = "branch_infeasible"
                break
            label = arch.segment(x, target)
            if label in ("peak", "trough"):
                x = peak if label == "peak" else trough
                equation = arch.load(x) - target
                status = "converged"
                break
            # A force residual alone provides almost no position information
            # at a fold. Check a small interval on the same monotone branch.
            left, right = x - POSITION_RADIUS, x + POSITION_RADIUS
            if label == "upper":
                right = min(right, peak)
            elif label == "inverted":
                left = max(left, trough)
            else:
                left, right = max(left, peak), min(right, trough)
            low, high = sorted((arch.load(left), arch.load(right)))
            if low <= target <= high:
                status = "converged"
                break
            if abs(arch.tangent(x)) < 1e-13:
                status = "unresolved_fold"
                break
        if iteration == limit:
            status = "iteration_limit"
            break
        slope = arch.tangent(x)
        if abs(slope) < 1e-13:
            status = "zero_tangent"
            break
        trial = x - equation / slope
        if not isfinite(trial) or abs(trial) > 1e6:
            status = "escape"
            break
        x = trial
    return dict(x=x, p=target, residual=abs(equation), iterations=iteration,
                status=status, segment=arch.segment(x, target) if status == "converged" else "")


def true_roots(arch, target):
    """On each monotone interval bracket one root; a shared endpoint is added once."""
    from scipy.optimize import brentq
    left, right = -1., 3.
    while arch.load(left) > target:
        left *= 2
    while arch.load(right) < target:
        right *= 2
    ends = [left, arch.peak_x, 2 - arch.peak_x, right]
    roots = []
    for x in ends:
        if arch.load(x) == target:
            roots.append(x)
    for a, b in zip(ends, ends[1:]):
        if (arch.load(a) - target) * (arch.load(b) - target) < 0:
            roots.append(brentq(lambda z: arch.load(z) - target, a, b, xtol=1e-14))
    return sorted(roots)


def load_sequence(arch, fraction):
    peak = arch.load(arch.peak_x)
    last_x, last_segment = 0., "upper"
    rows = []
    for i in range(1, int(1 / fraction) + 2):
        row = newton(arch, peak * i * fraction, last_x)
        row.update(step=i, fraction=i * fraction, dx=row["x"] - last_x,
                   jump=bool(row["segment"] and row["segment"] not in ("peak", "trough")
                             and row["segment"] != last_segment))
        rows.append(row)
        if row["status"] != "converged":
            break
        last_x = row["x"]
        if row["segment"] not in ("peak", "trough"):
            last_segment = row["segment"]
    return rows


def arc_path(arch, ds, stop=2.2):
    """Pseudo-arclength, correct in the hyperplane normal to the old unit tangent."""
    x, p = 0., 0.
    path = [dict(step=0, x=x, p=p, residual=0., plane=0., iterations=0,
                 forward=1., status="converged", segment="upper")]
    for step in range(1, int(12 / ds) + 2):
        old_slope = arch.tangent(x)
        norm = hypot(1, old_slope)
        tx, tp = 1/norm, old_slope/norm
        x0, p0 = x + ds*tx, p + ds*tp
        x, p = x0, p0
        for iteration in range(41):
            balance = arch.load(x) - p
            plane = tx*(x - x0) + tp*(p - p0)
            if max(abs(balance), abs(plane)) <= TOL:
                status = "converged"
                break
            if iteration == 40:
                status = "iteration_limit"
                break
            slope = arch.tangent(x)
            det = tx + tp*slope
            if abs(det) < 1e-13:
                status = "singular_corrector"
                break
            dx = -(plane + tp*balance)/det
            x += dx
            p += balance + slope*dx
        new_slope = arch.tangent(x)
        forward = (tx + tp*new_slope)/hypot(1, new_slope)
        if status == "converged" and (x <= path[-1]["x"] or forward <= 0):
            status = "orientation_lost"
        path.append(dict(step=step, x=x, p=p, residual=abs(balance), plane=abs(plane),
                         iterations=iteration, forward=forward, status=status,
                         segment=arch.segment(x) if status == "converged" else ""))
        if status != "converged" or x >= stop:
            return path
    path[-1]["status"] = "budget_exhausted"
    return path
