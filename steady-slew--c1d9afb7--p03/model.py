"""Sampled temperature loop. Power is in percentage points of rated power."""
from collections import deque
from dataclasses import dataclass
from itertools import product
from math import expm1
from random import Random
from typing import NamedTuple

STRATEGIES = ("plain", "conditional", "tracking")
AMBIENT = 23.0
LIMIT = 50.0
KP = 4.0
KI = 0.035
RECOVERY = 600


@dataclass(frozen=True)
class Case:
    gain: float
    tau: int
    delay: int
    hold: int
    seed: int | None

    @property
    def id(self):
        noise = "clean" if self.seed is None else f"n{self.seed}"
        return f"h{self.hold}-g{round(self.gain * 100)}-t{self.tau}-d{self.delay}-{noise}"


def design():
    factors = ((0.72, 0.92), (120, 175), (0, 16), (5, 30, 420, 900), (None, 7, 29, 53))
    return [Case(*values) for values in product(*factors)]


class Sample(NamedTuple):
    time_s: int
    target_c: float
    true_c: float
    measured_c: float
    integral_pct: float
    raw_pct: float
    limited_pct: float
    delayed_pct: float


def integrate(strategy, state, error, raw, limited, tracking_time):
    rate = KI * error
    if strategy == "conditional" and (raw - limited) * error > 0:
        return state
    if strategy == "tracking":
        rate += (limited - raw) / tracking_time
    return state + rate  # The sampling period is exactly one second.


def simulate(case, strategy, tracking_time=45.0):
    if strategy not in STRATEGIES:
        raise ValueError(f"Unknown strategy {strategy}")
    if not 0 < tracking_time < float("inf"):
        raise ValueError("Tracking time must be finite and positive")
    temp = AMBIENT
    integral = 0.0
    history = deque([0.0] * case.delay)
    heat_fraction = -expm1(-1.0 / case.tau)
    rng = Random(case.seed) if case.seed is not None else None
    for t in range(case.hold + RECOVERY):
        target = 80.0 if t < case.hold else 45.0
        measured = temp if rng is None else round((temp + rng.gauss(0.0, 0.15)) * 4.0) / 4.0
        error = target - measured
        raw = KP * error + integral
        limited = max(0.0, min(LIMIT, raw))
        history.append(limited)
        delayed = history.popleft()
        yield Sample(t, target, temp, measured, integral, raw, limited, delayed)
        integral = integrate(strategy, integral, error, raw, limited, tracking_time)
        temp += (AMBIENT + case.gain * delayed - temp) * heat_fraction


def score(case, samples):
    previous = 0.0
    travel = 0.0
    iae = 0.0
    release = None
    last_outside = -1
    for sample in samples:
        t = sample.time_s - case.hold
        if t == 0:
            switch_integral = sample.integral_pct
        if t >= 0:
            error = abs(sample.target_c - sample.true_c)
            iae += error
            travel += abs(previous - sample.limited_pct)
            if release is None and sample.limited_pct < LIMIT:
                release = t
            if error > 0.5:
                last_outside = t
        previous = sample.limited_pct
    settle = last_outside + 1
    return dict(iae_c_s=iae, release_s=release, settled_s=settle if RECOVERY - settle >= 30 else None,
                travel_pct=travel, switch_integral_pct=switch_integral)
