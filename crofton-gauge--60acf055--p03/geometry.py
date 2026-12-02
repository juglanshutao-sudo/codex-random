"""Square sampling lattice and its independent continuous-geometry reference."""
from dataclasses import dataclass
from functools import lru_cache
import math

TIE = 8 * math.ulp(1.0)
MAX_CELLS = 4_000_000


def finite(value, name, positive=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} needs a real number")
    try:
        value = float(value)
    except OverflowError as exc:
        raise ValueError(f"{name} exceeds double precision") from exc
    if not math.isfinite(value) or (positive and value <= 0):
        raise ValueError(f"{name} must be {'positive and ' if positive else ''}finite")
    return value


@dataclass(frozen=True)
class Shape:
    kind: str
    width: float
    height: float

    def __post_init__(self):
        if self.kind not in ("circle", "ellipse", "rectangle"):
            raise ValueError("shape must be circle, ellipse or rectangle")
        for key in ("width", "height"):
            value = finite(getattr(self, key), key, positive=True)
            if not 1e-100 <= value <= 1e100:
                raise ValueError(f"{key} outside supported physical range [1e-100, 1e100]")
            object.__setattr__(self, key, value)
        if self.kind == "circle" and self.width != self.height:
            raise ValueError("circle requires matching width and height")


@lru_cache(maxsize=256)
def reference(shape):
    """Length and conservative truncation bound (before floating-point rounding)."""
    a, b = sorted((shape.width / 2, shape.height / 2), reverse=True)
    if shape.kind == "rectangle":
        return 4 * (a + b), 0.0
    if a == b:
        return 2 * math.pi * a, 0.0
    # Integrate normalized speed f=sqrt(sin² t+r² cos² t) on [0,pi/2].
    # f''=r²/f³-f with r<=f<=1, hence |f''|<=1/r.
    ratio = b / a
    interval = math.pi / 2
    coefficient = interval ** 3 / (6 * ratio)
    # Using L>=4a, guarantee quadrature error <=1e-8*L.
    panels = math.ceil(math.sqrt(coefficient / 4e-8))
    if panels > 1_000_000:
        raise ValueError("ellipse aspect ratio exceeds quadrature budget")
    step = interval / panels
    def speed(i):
        t = (i + 0.5) * step
        return math.hypot(math.sin(t), ratio * math.cos(t))
    return 4 * a * step * math.fsum(map(speed, range(panels))), a * coefficient / panels ** 2


def wrap(value, period):
    # With a tiny negative input, the correctly rounded remainder can be
    # exactly 'period'. Store that seam as 0 to preserve a half-open range.
    reduced = value % period
    return 0.0 if reduced == period else reduced


def rotation(angle):
    # Exact quarter turns preserve axes even when centers lie on a boundary.
    quadrant, base = divmod(wrap(angle, 360), 90)
    c, s = math.cos(math.radians(base)), math.sin(math.radians(base))
    return ((c, s), (-s, c), (-c, -s), (s, -c))[int(quadrant)]


def raster(shape, pitch, angle, phase_x, phase_y):
    pitch = finite(pitch, "pitch", positive=True)
    angle = finite(angle, "angle")
    phase_x = wrap(finite(phase_x, "phase_x"), 1)
    phase_y = wrap(finite(phase_y, "phase_y"), 1)
    a, b = shape.width / (2 * pitch), shape.height / (2 * pitch)
    if not all(0 < r < MAX_CELLS for r in (a, b)):
        raise ValueError("pixel radii outside representable raster budget")
    c, s = rotation(0 if shape.kind == "circle" else angle)
    dx, dy = abs(a*c) + abs(b*s), abs(a*s) + abs(b*c)
    xmin = math.floor(phase_x - dx) - 1
    xmax = math.ceil(phase_x + dx) + 1
    ymin = math.floor(phase_y - dy) - 1
    ymax = math.ceil(phase_y + dy) + 1
    if (xmax - xmin + 1) * (ymax - ymin + 1) > MAX_CELLS:
        raise ValueError(f"mask exceeds {MAX_CELLS:,}-cell budget")
    rows = []
    for y in range(ymin, ymax + 1):
        row = 0
        ry = y - phase_y
        for i, x in enumerate(range(xmin, xmax + 1)):
            rx = x - phase_x
            u, v = rx*c + ry*s, -rx*s + ry*c
            if shape.kind == "rectangle":
                inside = abs(u) <= a*(1 + TIE) and abs(v) <= b*(1 + TIE)
            else:
                inside = math.hypot(u/a, v/b) <= 1 + TIE
            if inside:
                row |= 1 << i
        rows.append(row)
    return rows, xmax - xmin + 1
