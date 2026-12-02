"""Cell-averaged constant-speed transport on the periodic unit interval."""
from dataclasses import dataclass
from math import ceil, fmod, isfinite

import numpy as np


@dataclass(frozen=True)
class Case:
    shape: str
    cells: int
    cfl: float
    speed: float
    phase: float = 0.0  # displacement of the initial profile, in cells
    time: float = 0.375

    def __post_init__(self):
        if self.shape not in ("sine", "hat"):
            raise ValueError("shape must be sine or hat")
        if not isinstance(self.cells, int) or self.cells < 4:
            raise ValueError("cells must be an integer >= 4")
        if not 0 < self.cfl <= 1:
            raise ValueError("CFL must be in (0, 1]")
        if not isfinite(self.speed) or self.speed == 0:
            raise ValueError("speed must be finite and nonzero")
        if not isfinite(self.time) or self.time < 0 or not isfinite(self.phase):
            raise ValueError("time must be nonnegative and finite, phase must be finite")


def exact(case, time):
    """Analytic cell averages. Interval intersections handle wrapped hat edges."""
    n = case.cells
    # Reduce each displacement before adding them. A huge integer phase can
    # otherwise round away the entire travel distance of an ordinary run.
    initial = fmod(case.phase, n) / n
    travel = fmod(case.speed * time, 1.0)
    shift = (initial + travel) % 1.0
    left = np.arange(n) / n
    if case.shape == "sine":
        centers = left + 0.5 / n
        return 0.5 + 0.45 * np.sinc(1.0 / n) * np.cos(2 * np.pi * (centers - shift))
    start = (0.25 + shift) % 1.0
    right = (np.arange(n) + 1) / n
    overlap = np.zeros(n)
    for a in (start, start - 1.0):
        overlap += np.maximum(0, np.minimum(right, a + 0.25) - np.maximum(left, a))
    return n * overlap


def step(q, courant, method):
    """Use the same signed, conservative flux difference for both methods."""
    if method not in ("upwind", "minmod"):
        raise ValueError("method must be upwind or minmod")
    direction = 1 if courant >= 0 else -1
    entering = np.roll(q, direction)
    face = q
    c = abs(courant)
    if method == "minmod":
        back = q - entering
        forward = np.roll(q, -direction) - q
        slope = np.where(np.sign(back) == np.sign(forward),
                         np.sign(back) * np.minimum(abs(back), abs(forward)), 0.0)
        face = q + (0.5 * (1.0 - c)) * slope
    return q - c * (face - np.roll(face, direction))


def variation(q):
    return float(abs(q - np.roll(q, 1)).sum())


def solve(case, method):
    q = exact(case, 0)
    lo, hi = float(q.min()), float(q.max())
    mass = float(q.mean())
    tv = variation(q)
    travel = abs(case.speed) * case.time * case.cells
    steps = ceil(travel / case.cfl)
    c = travel / steps if steps else 0.0
    drift = bounds = tv_rise = 0.0
    for _ in range(steps):
        q = step(q, np.copysign(c, case.speed), method)
        drift = max(drift, abs(float(q.mean()) - mass))
        bounds = max(bounds, lo - float(q.min()), float(q.max()) - hi)
        next_tv = variation(q)
        tv_rise = max(tv_rise, next_tv - tv)
        tv = next_tv
    error = abs(q - exact(case, case.time))
    metrics = dict(vars(case), method=method, steps=steps, actual_cfl=c,
                   l1=float(error.mean()), linf=float(error.max()),
                   mass_drift=drift, bounds_excess=bounds, tv_step_rise=tv_rise,
                   final_tv=tv)
    return q, metrics
