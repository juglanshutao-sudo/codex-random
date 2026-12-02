"""Exact coincidence geometry for a finite, physically printable vernier."""
from dataclasses import dataclass
from fractions import Fraction as F
import math


@dataclass(frozen=True)
class Kit:
    direction: str
    pitch: F
    divisions: int
    travel_steps: int

    def __post_init__(self):
        if self.direction not in ("direct", "retrograde"):
            raise ValueError("direction must be direct or retrograde")
        if not F(1, 2) <= self.pitch <= 20:
            raise ValueError("pitch must be between 0.5 and 20 mm")
        if type(self.divisions) is not int or not 2 <= self.divisions <= 50:
            raise ValueError("divisions must be an integer from 2 to 50")
        if type(self.travel_steps) is not int or not 1 <= self.travel_steps <= 250:
            raise ValueError("travel_steps must be an integer from 1 to 250")
        if (self.last - self.first) * self.pitch > 165:
            raise ValueError("scale exceeds the 165 mm printable span; reduce pitch, travel or divisions")

    @property
    def unit(self):
        return self.pitch / self.divisions

    @property
    def first(self):
        return 0 if self.direction == "direct" else -self.divisions - 1

    @property
    def last(self):
        return self.travel_steps + (self.divisions - 1 if self.direction == "direct" else 0)

    @property
    def travel(self):
        return self.pitch * self.travel_steps

    def slider_offset(self, j):
        return j * (self.pitch - self.unit if self.direction == "direct" else -self.pitch - self.unit)

    def check_tolerance(self, tolerance):
        if not 0 <= tolerance <= self.pitch:
            raise ValueError("tolerance must be between zero and one main pitch, inclusive")


def forward(kit, x, tolerance):
    kit.check_tolerance(tolerance)
    if not 0 <= x <= kit.travel:
        raise ValueError(f"displacement outside printed travel [0, {kit.travel}] mm")
    ledger, matches = [], []
    for j in range(kit.divisions + 1):
        pos = x + kit.slider_offset(j)
        index = pos / kit.pitch
        # Include all admissible matches even when the tolerance reaches one pitch.
        lower = max(kit.first, math.ceil((pos - tolerance) / kit.pitch))
        upper = min(kit.last, math.floor((pos + tolerance) / kit.pitch))
        nearest = sorted({math.floor(index), math.ceil(index)})
        minimum = min(abs(pos - m * kit.pitch) for m in nearest)
        for m in sorted(set(range(lower, upper + 1)) |
                        {m for m in nearest if abs(pos - m * kit.pitch) == minimum}):
            residual = pos - m * kit.pitch
            row = dict(j=j, m=m, slider_mm=pos, main_mm=m * kit.pitch,
                       signed_gap_mm=residual, nominal_mm=x - residual,
                       matches=abs(residual) <= tolerance)
            ledger.append(row)
            if row["matches"]:
                matches.append(row)
    centers = sorted({v["nominal_mm"] for v in matches})
    return dict(displacement_mm=x, tolerance_mm=tolerance, resolution_mm=kit.unit,
                distinct_nominals_mm=centers, ledger=ledger, matches=matches)


def union(bands):
    merged = []
    for low, high in sorted(bands):
        if merged and low <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(high, merged[-1][1]))
        else:
            merged.append((low, high))
    return merged


def intersect(left, right):
    i = j = 0
    result = []
    while i < len(left) and j < len(right):
        low = max(left[i][0], right[j][0])
        high = min(left[i][1], right[j][1])
        if low <= high:
            result.append((low, high))
        if left[i][1] < right[j][1]:
            i += 1
        else:
            j += 1
    return result


def inverse(kit, observations, tolerance, window=None):
    """Each given mark must match. An unknown main index is a disjunction."""
    kit.check_tolerance(tolerance)
    low, high = window if window is not None else (F(0), kit.travel)
    if not 0 <= low <= high <= kit.travel:
        raise ValueError(f"window must be inside [0, {kit.travel}] mm and ordered")
    if not observations:
        raise ValueError("at least one observed mark is required")
    intervals, evidence = [(low, high)], []
    for j, main in observations:
        if not 0 <= j <= kit.divisions:
            raise ValueError(f"slider index must be in [0, {kit.divisions}]")
        if main is not None and not kit.first <= main <= kit.last:
            raise ValueError(f"main index must be in [{kit.first}, {kit.last}]")
        possible = range(kit.first, kit.last + 1) if main is None else [main]
        bands = []
        for m in possible:
            center = m * kit.pitch - kit.slider_offset(j)
            a, b = max(low, center - tolerance), min(high, center + tolerance)
            if a <= b:
                bands.append((a, b))
                evidence.append(dict(j=j, m=m, nominal_mm=center, interval_mm=(a, b)))
        intervals = intersect(intervals, union(bands))
    return dict(window_mm=(low, high), tolerance_mm=tolerance, witnesses=evidence,
                intervals_mm=intervals)
