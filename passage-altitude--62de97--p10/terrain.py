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
        reader = csv.reader(source, strict=True)
        if next(reader, None) != ["distance_m", "height_m"]:
            raise ValueError("expected CSV columns distance_m,height_m on line 1")
        points = []
        try:
            for row in reader:
                message = f"profile line {reader.line_num}"
                if len(row) != 2:
                    raise ValueError(f"{message}: expected two fields")
                try:
                    distance, height = map(float, row)
                except ValueError:
                    raise ValueError(f"{message}: expected numeric distance and height") from None
                if not (0 <= distance <= 10000000 and -20000 <= height <= 20000):
                    raise ValueError(f"{message}: non-finite or out-of-range coordinate")
                if (not points and distance != 0) or (points and distance <= points[-1][0]):
                    raise ValueError(f"{message}: distances must start at zero and increase")
                if len(points) >= 100000:
                    raise ValueError(f"{message}: route exceeds 100000 points")
                points.append((distance, height))
        except csv.Error as error:
            raise ValueError(f"profile line {reader.line_num}: {error}") from error
    if len(points) < 2:
        raise ValueError("provide at least two profile points")
    return np.array(points, dtype=float).T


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
