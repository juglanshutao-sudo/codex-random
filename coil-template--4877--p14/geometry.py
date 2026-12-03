"""Tight-wound radial-pitch model. All lengths are millimetres."""
import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Coil:
    length: float
    thickness: float
    mandrel: float

    @property
    def initial(self):
        return self.mandrel + self.thickness / 2

    @property
    def pitch(self):
        return self.thickness / math.tau

    def arc(self, theta):
        """Stable difference of two Archimedean spiral arc primitives."""
        a, b = self.initial, self.pitch
        dr = b * theta
        end = a + dr
        h0, h1 = math.hypot(a, b), math.hypot(end, b)
        dh = dr * (a + end) / (h0 + h1)
        log_ratio = math.log1p((dr + dh) / (a + h0))
        return (dr * h1 + a * dh + b * b * log_ratio) / (2 * b)

    def angle(self):
        low, high = 0.0, self.length / math.hypot(self.initial, self.pitch)
        for _ in range(64):
            mid = (low + high) / 2
            if self.arc(mid) < self.length:
                low = mid
            else:
                high = mid
        return (low + high) / 2

    def envelope(self, theta):
        return self.initial + self.pitch * theta + self.thickness / 2
