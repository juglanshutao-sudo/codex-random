"""Distance-indexed terrain and vertical-hysteresis landmarks."""
from dataclasses import dataclass
import csv
import math
import random

import numpy as np


@dataclass(frozen=True)
class Landmark:
    kind: str
    distance: float
    height: float


def load_profile(path):
    with open(path, newline="", encoding="utf-8-sig") as source:
        reader = csv.DictReader(source)
        if reader.fieldnames != ["distance_m", "height_m"]:
            raise ValueError("expected CSV columns distance_m,height_m")
        points = [(float(r["distance_m"]), float(r["height_m"])) for r in reader]
    if len(points) < 2 or len(points) > 100000:
        raise ValueError("provide 2 to 100000 profile points")
    x, z = np.array(points, dtype=float).T
    if not np.isfinite(x).all() or not np.isfinite(z).all() or x[0] != 0 or np.any(np.diff(x) <= 0):
        raise ValueError("finite heights and increasing distances starting at zero required")
    if x[-1] > 10000000 or np.max(abs(z)) > 20000:
        raise ValueError("route exceeds supported distance or elevation")
    return x, z


def landscape(seed):
    rng = random.Random(seed)
    x = np.linspace(0, 6000, 401)
    z = np.full_like(x, 380.0)
    for segments, amplitude in [(4, 160), (9, 74), (19, 28), (37, 9)]:
        knots = np.array([rng.uniform(-amplitude, amplitude) for _ in range(segments + 1)])
        p = x / x[-1] * segments
        i = np.minimum(p.astype(int), segments - 1)
        f = p - i
        smooth = f*f*f*(10 + f*(-15 + 6*f))
        z += knots[i] + (knots[i+1]-knots[i])*smooth
    return x, z


def landmarks(x, z, rise):
    """Confirm a turn only after an opposite excursion of rise metres.

    Endpoints cannot be interior turns. A summit plateau uses its first sample.
    """
    if not math.isfinite(rise) or rise <= 0:
        raise ValueError("relief threshold must be positive")
    low = high = 0
    trend = 0
    events = []
    for i, value in enumerate(z):
        if trend >= 0 and value > z[high]:
            high = i
        if trend <= 0 and value < z[low]:
            low = i
        if trend >= 0 and z[high] - value >= rise:
            if trend > 0:
                events.append(Landmark("summit", float(x[high]), float(z[high])))
            trend = -1
            low = i
        elif trend <= 0 and value - z[low] >= rise:
            if trend < 0:
                events.append(Landmark("col", float(x[low]), float(z[low])))
            trend = 1
            high = i
    return events
