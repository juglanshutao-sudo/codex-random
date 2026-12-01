"""Finite-load rainflow cycles. Stresses and quantizer levels are decimal MPa."""
from collections import deque
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_EVEN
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
    for value in values:
        if not value.is_finite():
            raise ValueError("stress must be finite")
        if step:
            code = ((value - origin) / step).to_integral_value(rounding=ROUND_HALF_EVEN)
            yield origin + step * code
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
