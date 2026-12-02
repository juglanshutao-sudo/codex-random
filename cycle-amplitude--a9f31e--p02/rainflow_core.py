"""Finite-load rainflow cycles. Stresses and quantizer levels are decimal MPa."""
from collections import deque
from dataclasses import dataclass
from decimal import Decimal, localcontext
from fractions import Fraction
from math import fsum

ZERO = Decimal(0)


@dataclass(frozen=True)
class Cycle:
    start: int
    end: int
    span: Decimal
    mean: Decimal
    count: float

    @property
    def amplitude(self):
        return self.span / 2


def measured(values, step=ZERO, origin=ZERO):
    """Nearest quantizer code, ties to even. Zero step bypasses quantization."""
    if not step.is_finite() or step < 0 or not origin.is_finite():
        raise ValueError("step must be nonnegative and origin finite")
    origin_ratio, step_ratio = Fraction(origin), Fraction(step)
    for value in values:
        if not value.is_finite():
            raise ValueError("stress must be finite")
        if step:
            # Fraction preserves the side of a half-grid boundary before rounding.
            code = round((Fraction(value) - origin_ratio) / step_ratio)
            # Reconstruct the lattice point without rounding small offsets away.
            lower_digit = min(step.as_tuple().exponent, origin.as_tuple().exponent)
            upper_digit = max(origin.adjusted(), step.adjusted(), value.adjusted())
            with localcontext() as ctx:
                ctx.prec = max(ctx.prec, upper_digit - lower_digit + 4)
                point = origin + step * code
            yield point
        else:
            yield value


def reversals(values):
    """Include both endpoints; retain first sample of interior flat extrema."""
    values = iter(enumerate(values))
    last = next(values, None)
    if last is None:
        return
    yield last
    direction = 0
    last_index = last[0]
    for index, value in values:
        last_index = index
        if value == last[1]:
            continue
        sign = 1 if value > last[1] else -1
        if direction and sign != direction:
            yield last
        direction = sign
        last = (index, value)
    if direction:
        yield last_index, last[1]


def extract(values):
    """Count five fields per event in the order cycles close."""
    pending = deque()

    def event(a, b, weight):
        return Cycle(a[0], b[0], abs(b[1] - a[1]), (a[1] + b[1]) / 2, weight)

    for point in reversals(values):
        pending.append(point)
        while len(pending) >= 3:
            a, b, c = pending[-3], pending[-2], pending[-1]
            if abs(b[1] - a[1]) > abs(c[1] - b[1]):
                break
            if len(pending) == 3:
                yield event(a, b, 0.5)
                pending.popleft()
            else:
                yield event(a, b, 1.0)
                pending.pop()
                pending.pop()
                pending.pop()
                pending.append(c)
    while len(pending) >= 2:
        a = pending.popleft()
        yield event(a, pending[0], 0.5)


def proxy(cycles, exponent):
    """Amplitude-power sum, in MPa**exponent."""
    return fsum(cycle.count * float(cycle.amplitude)**exponent for cycle in cycles)
