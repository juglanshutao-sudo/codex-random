"""Exact SI values, units, and point/interval arithmetic."""
from dataclasses import dataclass
from fractions import Fraction

BASE = ("m", "kg", "s", "A", "dK", "mol", "cd")
ZERO = (0,) * len(BASE)
TEMP = (0, 0, 0, 0, 1, 0, 0)


class Fault(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def combine_dims(left, right, sign):
    return tuple(a + sign * b for a, b in zip(left, right))


def dimension(dims):
    return "*".join(f"{name}^{n}" if n != 1 else name
                    for name, n in zip(BASE, dims) if n) or "1"


def bounded(number, dims):
    if max(number.numerator.bit_length(), number.denominator.bit_length()) > 4096:
        raise Fault("E_LIMIT", "exact result exceeds the 4096-bit numeric limit")
    if max(map(abs, dims)) > 256:
        raise Fault("E_LIMIT", "a dimension exponent exceeds 256")


@dataclass(frozen=True)
class Quantity:
    n: Fraction
    dims: tuple = ZERO
    point: bool = False

    def __post_init__(self):
        bounded(self.n, self.dims)
        if self.point and self.n < 0:
            raise Fault("E_ZERO_K", "temperature falls below absolute zero (0 K)")

    def kind(self):
        if self.point:
            return "temperature point"
        if self.dims == TEMP:
            return "temperature interval"
        return dimension(self.dims)


@dataclass(frozen=True)
class Unit:
    scale: Fraction
    dims: tuple
    offset: Fraction | None = None

    @property
    def point(self):
        return self.offset is not None

    def value(self, n):
        return Quantity(n * self.scale + (self.offset or 0), self.dims, self.point)

    def read(self, q):
        if self.dims != q.dims:
            raise Fault("E_DIM", f"cannot convert {q.kind()} to {dimension(self.dims)}")
        if self.point != q.point:
            target = "point" if self.point else "interval"
            raise Fault("E_AFFINE", f"cannot display {q.kind()} on a temperature {target} scale")
        projected = (q.n - (self.offset or 0)) / self.scale
        bounded(projected, self.dims)
        return projected


def unit(scale, dims, offset=None):
    return Unit(Fraction(scale), dims, None if offset is None else Fraction(offset))


def dim(m=0, kg=0, s=0):
    return (m, kg, s, 0, 0, 0, 0)


UNITS = {
    name: unit(1, tuple(int(i == j) for j in range(7)))
    for i, name in enumerate(BASE)
}
UNITS.update({
    "1": unit(1, ZERO), "mm": unit("0.001", dim(m=1)),
    "cm": unit("0.01", dim(m=1)), "km": unit(1000, dim(m=1)),
    "in": unit("0.0254", dim(m=1)), "ft": unit("0.3048", dim(m=1)),
    "g": unit("0.001", dim(kg=1)), "min": unit(60, dim(s=1)),
    "h": unit(3600, dim(s=1)), "L": unit("0.001", dim(m=3)),
    "galUS": unit("0.003785411784", dim(m=3)), "Hz": unit(1, dim(s=-1)),
    "N": unit(1, dim(1, 1, -2)), "Pa": unit(1, dim(-1, 1, -2)),
    "kPa": unit(1000, dim(-1, 1, -2)), "J": unit(1, dim(2, 1, -2)),
    "kJ": unit(1000, dim(2, 1, -2)), "W": unit(1, dim(2, 1, -3)),
    "kW": unit(1000, dim(2, 1, -3)), "kWh": unit(3600000, dim(2, 1, -2)),
    "dC": unit(1, TEMP), "dF": unit("5/9", TEMP),
    "K": unit(1, TEMP, 0), "degC": unit(1, TEMP, "273.15"),
    "degF": unit("5/9", TEMP, Fraction("459.67") * Fraction(5, 9)),
})


def calculate(op, a, b):
    if op in ("+", "-"):
        if a.dims != b.dims:
            raise Fault("E_DIM", f"cannot {op} unlike quantities ({a.kind()} and {b.kind()})")
        if op == "+":
            if a.point and b.point:
                raise Fault("E_AFFINE", "adding two temperature points depends on the origin; add an interval or subtract the points")
            return Quantity(a.n + b.n, a.dims, a.point or b.point)
        if b.point and not a.point:
            raise Fault("E_AFFINE", "cannot subtract a temperature point from an interval")
        return Quantity(a.n - b.n, a.dims, a.point and not b.point)

    if a.point or b.point:
        raise Fault("E_AFFINE", f"temperature points cannot use '{op}'; subtract a reference point to get an interval")
    if op == "*":
        return Quantity(a.n * b.n, combine_dims(a.dims, b.dims, 1))
    if op == "/":
        if not b.n:
            raise Fault("E_DIV_ZERO", "division by zero")
        return Quantity(a.n / b.n, combine_dims(a.dims, b.dims, -1))
    if b.dims != ZERO or b.n.denominator != 1 or abs(b.n) > 32:
        raise Fault("E_EXP", "the exponent must be a dimensionless integer from -32 to 32")
    k = int(b.n)
    if not a.n and k < 0:
        raise Fault("E_DIV_ZERO", "zero cannot have a negative exponent")
    return Quantity(a.n ** k, tuple(k * n for n in a.dims))
