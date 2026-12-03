"""Fan Datum geometry. All distances are millimetres. x points to treble, y to saddle."""
from dataclasses import dataclass
from math import dist, isfinite, sqrt


def division(fret):
    return 1.0 - 2.0 ** (-fret / 12.0)


def between(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


@dataclass(frozen=True)
class Spec:
    treble: float = 635.0
    bass: float = 673.1
    nut_spread: float = 35.0
    bridge_spread: float = 54.0
    strings: int = 6
    frets: int = 24
    neutral: int = 8
    nut_margin: float = 3.0
    end_extra: float = 6.0

    def validate(self):
        for key, lower, upper in (
            ("treble", 100, 1500), ("bass", 100, 1500),
            ("nut_spread", 8, 100), ("bridge_spread", 8, 120),
            ("nut_margin", 0.5, 10), ("end_extra", 0, 20),
        ):
            value = getattr(self, key)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not lower <= value <= upper or not isfinite(value):
                raise ValueError(f"{key} must be a finite number from {lower} to {upper} mm")
        for key, lower, upper in (("strings", 2, 16), ("frets", 1, 36), ("neutral", 0, self.frets)):
            value = getattr(self, key)
            if type(value) is not int or not lower <= value <= upper:
                raise ValueError(f"{key} must be an integer from {lower} to {upper}")
        if max(self.nut_spread, self.bridge_spread) * (1 + 2 * self.nut_margin / self.nut_spread) > 142:
            raise ValueError("maximum extrapolated board width exceeds the 142 mm drawing envelope")


class Board:
    def __init__(self, spec):
        spec.validate()
        self.spec = spec
        self.margin_fraction = spec.nut_margin / spec.nut_spread
        delta = (spec.bridge_spread - spec.nut_spread) / 2
        neutral = division(spec.neutral)
        self.nuts = []
        self.bridges = []
        for side, length in ((-1, spec.bass), (1, spec.treble)):
            height = sqrt(length**2 - delta**2)
            self.nuts.append((side * spec.nut_spread / 2, -neutral * height))
            self.bridges.append((side * spec.bridge_spread / 2, (1 - neutral) * height))
        centre_height = sum(b[1] - n[1] for n, b in zip(self.nuts, self.bridges)) / 2
        self.end_q = division(spec.frets) + spec.end_extra / centre_height
        if self.end_q >= 1:
            raise ValueError("fingerboard end reaches or passes the theoretical saddle")
        for side in self.edge_parameters:
            if self.point(side, 1)[1] <= self.point(side, 0)[1]:
                raise ValueError("outer scale difference reverses a fingerboard edge")
            dx, dy = (b - a for a, b in zip(self.point(side, 0), self.point(side, 1)))
            for q in (0, 1):
                left, right = self.point(0, q), self.point(1, q)
                # The bilinear map's Jacobian is affine. Its corner signs bound the full plane patch.
                if (right[0]-left[0])*dy - (right[1]-left[1])*dx <= 0:
                    raise ValueError("non-monotone fan: a fret or string would cross back over the layout")

    @property
    def edge_parameters(self):
        return (-self.margin_fraction, 1 + self.margin_fraction)

    def point(self, u, q):
        """u = 0 for bass, 1 for treble. q = 0 at nut and 1 at saddle."""
        nut = between(*self.nuts, u)
        bridge = between(*self.bridges, u)
        return between(nut, bridge, q)

    def string_parameter(self, string):
        if not 1 <= string <= self.spec.strings:
            raise ValueError("string index out of range")
        return (self.spec.strings - string) / (self.spec.strings - 1)

    def scale(self, u):
        return dist(self.point(u, 0), self.point(u, 1))

    def crossline(self, q):
        return [self.point(u, q) for u in self.edge_parameters]
