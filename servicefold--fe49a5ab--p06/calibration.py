"""Convert feed-defined linear reference values to geometric chainage."""
from bisect import bisect_left
from math import isfinite


def value(row, label):
    raw = row.get("shape_dist_traveled", "")
    if raw == "":
        return None
    try:
        number = float(raw)
        if isfinite(number) and number >= 0:
            return number
    except ValueError:
        pass
    raise ValueError(f"{label}: invalid shape_dist_traveled {raw!r}")


class Calibration:
    def __init__(self, shape, chain):
        self.values = []
        self.metres = []
        self.status = "available"
        for row, distance in zip(shape, chain):
            number = value(row, f"shape point {row['shape_pt_sequence']}")
            if number is None:
                continue
            if self.values and number <= self.values[-1]:
                if number == self.values[-1] and distance == self.metres[-1]:
                    continue
                self.status = "ambiguous-or-decreasing-shape-distances"
            self.values.append(number)
            self.metres.append(distance)
        if len(self.values) < 2:
            self.status = "insufficient-shape-distances"

    def interpolate(self, number):
        if self.status != "available":
            return None, "declared-uncalibrated"
        if not self.values[0] <= number <= self.values[-1]:
            return None, "declared-out-of-range"
        hi = bisect_left(self.values, number)
        if self.values[hi] == number:
            return self.metres[hi], None
        lo = hi - 1
        fraction = (number - self.values[lo]) / (self.values[hi] - self.values[lo])
        return self.metres[lo] + fraction*(self.metres[hi] - self.metres[lo]), None
