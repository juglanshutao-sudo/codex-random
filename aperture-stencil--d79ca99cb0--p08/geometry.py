"""Membership at image coordinates. Positive angles go from +x toward +y."""
from dataclasses import dataclass, field
import math


def rotation(degrees):
    angle = degrees % 360
    quadrants = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}
    if angle in quadrants:
        return quadrants[angle]
    return math.cos(math.radians(angle)), math.sin(math.radians(angle))


@dataclass(frozen=True)
class Shape:
    name: str
    args: tuple
    include: bool = True
    line: int = 0
    cosine: float = field(init=False, repr=False)
    sine: float = field(init=False, repr=False)

    def __post_init__(self):
        nargs = {"circle": 3, "annulus": 4, "ellipse": 5, "box": 5}
        if self.name not in nargs or len(self.args) != nargs[self.name]:
            raise ValueError(f"wrong argument count or unknown shape {self.name!r}")
        if any(not math.isfinite(v) or abs(v) > 1e12 for v in self.args):
            raise ValueError("values must be finite and have magnitude at most 1e12")
        sizes = self.args[2:-1] if len(self.args) == 5 else self.args[2:]
        if min(sizes) <= 0 or (self.name == "box" and min(sizes) / 2 == 0):
            raise ValueError("radii and dimensions must be positive")
        if self.name == "annulus" and sizes[0] >= sizes[1]:
            raise ValueError("annulus needs inner radius < outer radius")
        cosine, sine = rotation(self.args[-1] if len(self.args) == 5 else 0)
        object.__setattr__(self, "cosine", cosine)
        object.__setattr__(self, "sine", sine)

    @property
    def area(self):
        a = self.args
        if self.name == "circle":
            return math.pi * a[2] ** 2
        if self.name == "annulus":
            return math.pi * (a[3] - a[2]) * (a[3] + a[2])
        return a[2] * a[3] * (math.pi if self.name == "ellipse" else 1)

    def bounds(self, width, height):
        a = self.args
        if self.name == "circle":
            rx = ry = a[2]
        elif self.name == "annulus":
            rx = ry = a[3]
        else:
            scale = 0.5 if self.name == "box" else 1
            rx = scale * (abs(a[2] * self.cosine) + abs(a[3] * self.sine))
            ry = scale * (abs(a[2] * self.sine) + abs(a[3] * self.cosine))
        return (max(1, math.floor(a[0] - rx)), min(width, math.ceil(a[0] + rx)),
                max(1, math.floor(a[1] - ry)), min(height, math.ceil(a[1] + ry)))

    def contains(self, x, y):
        a = self.args
        dx, dy = x - a[0], y - a[1]
        if self.name == "circle":
            return math.hypot(dx, dy) <= a[2]
        if self.name == "annulus":
            return a[2] <= math.hypot(dx, dy) <= a[3]
        u = self.cosine * dx + self.sine * dy
        v = -self.sine * dx + self.cosine * dy
        if self.name == "box":
            return (abs(u) <= math.nextafter(a[2] / 2, math.inf) and
                    abs(v) <= math.nextafter(a[3] / 2, math.inf))
        return math.hypot(u / a[2], v / a[3]) <= math.nextafter(1.0, math.inf)
