"""One-dimensional free fall with instantaneous restitution at y=0."""
from dataclasses import dataclass
from math import ceil, isfinite, sqrt
from sys import float_info


@dataclass(frozen=True)
class Case:
    height: float
    gravity: float
    restitution: float
    dt: float

    def __post_init__(self):
        if not all(map(isfinite, (self.height, self.gravity, self.restitution, self.dt))):
            raise ValueError("all parameters must be finite")
        if min(self.height, self.gravity, self.dt) <= 0 or not 0 <= self.restitution <= 1:
            raise ValueError("height, gravity and step must be positive; restitution must be in [0,1]")
        if not all(x > 0 and isfinite(x) for x in (self.t0, self.gravity * self.height, self.stop)):
            raise ValueError("derived time or energy exceeds floating-point range")
        if self.gravity * self.height < float_info.min:
            raise ValueError("release energy is below the normal binary64 range")
        steps = self.stop / self.dt
        if not isfinite(steps) or steps > 1_000_000:
            raise ValueError("experiment would exceed 1,000,000 grid steps")

    @property
    def t0(self):
        # Split the radicals when the intermediate square would under/overflow.
        squared = 2 * self.height / self.gravity
        if float_info.min <= squared < float("inf"):
            return sqrt(squared)
        return (sqrt(self.height) / sqrt(self.gravity)) * sqrt(2.0)

    @property
    def stop(self):
        if self.restitution == 1:
            return 16 * self.t0
        return 1.25 * self.t0 * (1 + self.restitution) / (1 - self.restitution)


@dataclass(frozen=True)
class Hit:
    t: float
    before: float
    after: float
    penetration: float


@dataclass
class Run:
    hits: list[Hit]
    rest_time: float | None
    tail_start: float | None
    final_height: float
    final_velocity: float


def fly(y, v, g, duration):
    end_y = y + duration * (v - 0.5 * g * duration)
    end_v = v - g * duration
    if not isfinite(end_y) or not isfinite(end_v):
        raise ValueError("free-flight state exceeds binary64 range; change physical units")
    return end_y, end_v


def localized(case):
    g, e = case.gravity, case.restitution
    y, v, t = case.height, 0.0, 0.0
    hits = []
    while t < case.stop:
        # First descending root from rest, then the positive root from floor level.
        flight = case.t0 if not hits else 2 * (v / g)
        if t + flight > case.stop:
            y, v = fly(y, v, g, case.stop - t)
            break
        if len(hits) >= 100_000:
            raise ValueError("experiment would exceed 100,000 localized impacts")
        t += flight
        before = v - g * flight
        y, v = 0.0, -e * before
        hits.append(Hit(t, before, v, 0.0))
        if e == 0:
            return Run(hits, t, None, 0.0, 0.0)
        if e < 1 and 2 * v / g <= 2 ** -40 * case.t0:
            # Sum the remaining flight times. Our observation window includes rest.
            rest = t + (2 * v / g) / (1 - e)
            return Run(hits, rest, t, 0.0, 0.0)
    return Run(hits, None, None, y, v)


def projected(case):
    g, e = case.gravity, case.restitution
    y, v, t = case.height, 0.0, 0.0
    hits = []
    for index in range(1, ceil(case.stop / case.dt) + 1):
        end = min(index * case.dt, case.stop)
        y, v = fly(y, v, g, end - t)
        t = end
        if y <= 0.0 and v < 0.0:
            before = v
            v = -e * before
            hits.append(Hit(t, before, v, -y))
            y = 0.0
            if e == 0:
                return Run(hits, t, None, y, v)
    return Run(hits, None, None, y, v)
