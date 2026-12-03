"""Membership at image coordinates. Positive angles go from +x toward +y."""
from decimal import Decimal, localcontext
from functools import lru_cache
from dataclasses import dataclass, field
import math


# In a box or an ellipse the signs of both projected axes may be flipped.
# Fold the orientation into one half turn before evaluating trigonometry.
def orientation(degrees):
    full = Decimal(str(degrees))
    half = full % 180
    return half + 180 if half < 0 else half


@lru_cache(maxsize=256)
def precise_axes(angle):
    """80-digit working coefficients, shared by symmetric orientations."""
    with localcontext() as ctx:
        ctx.prec = 80
        reflected = angle > 90
        acute = 180 - angle if reflected else angle
        swapped = acute > 45
        small = 90 - acute if swapped else acute
        if small == 0:
            cosine, sine = Decimal(1), Decimal(0)
        elif small == 30:
            cosine, sine = Decimal(3).sqrt() / 2, Decimal("0.5")
        elif small == 45:
            cosine = sine = Decimal("0.5").sqrt()
        else:
            # The series are evaluated only for angles between 0 and pi/4.
            pi = Decimal("3.141592653589793238462643383279502884197169399375105820974944592307816406286208998628")
            x = small * pi / 180
            minus_x2 = -(x * x)
            sine, cosine = x, Decimal(1)
            ds, dc = sine, cosine
            n = 1
            while True:
                ds *= minus_x2 / ((2*n) * (2*n+1))
                dc *= minus_x2 / ((2*n-1) * (2*n))
                if sine + ds == sine and cosine + dc == cosine:
                    break
                sine, cosine = sine + ds, cosine + dc
                n += 1
        if swapped:
            sine, cosine = cosine, sine
        return (-cosine if reflected else cosine), sine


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
        cosine, sine = map(float, precise_axes(orientation(self.args[-1] if len(self.args) == 5 else 0)))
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
        if self.name == "ellipse" and a[2] == a[3]:
            return math.hypot(dx, dy) <= a[2]
        u = abs(self.cosine * dx + self.sine * dy)
        v = abs(-self.sine * dx + self.cosine * dy)
        # Bound rounding in the center subtraction, two products and their sum.
        # The band triggers a higher-precision decision; it does not expand a mask.
        error = 8 * math.ulp(max(abs(dx), abs(dy)))
        if self.name == "box":
            w, h = a[2] / 2, a[3] / 2
            if u > w + error or v > h + error:
                return False
            if u < w - error and v < h - error:
                return True
        else:
            lower = math.hypot(max(0, u-error) / a[2], max(0, v-error) / a[3])
            if lower > math.nextafter(1., math.inf):
                return False
            upper = math.hypot((u+error) / a[2], (v+error) / a[3])
            if upper < math.nextafter(1., 0.):
                return True
        return self._on_or_inside(x, y)

    def _on_or_inside(self, x, y):
        with localcontext() as ctx:
            ctx.prec = 80
            a = self.args
            cosine, sine = precise_axes(orientation(a[4]))
            dx = Decimal(x) - Decimal(a[0])
            dy = Decimal(y) - Decimal(a[1])
            u, v = abs(cosine*dx + sine*dy), abs(cosine*dy - sine*dx)
            aa, bb = Decimal(a[2]), Decimal(a[3])
            # At 80 digits, reserve six trailing digits for trig/normalization
            # roundoff on the dimensionless comparison at the unit boundary.
            edge = Decimal(1) + Decimal("1e-74")
            if self.name == "box":
                return 2*u <= aa*edge and 2*v <= bb*edge
            return (u/aa)**2 + (v/bb)**2 <= edge
