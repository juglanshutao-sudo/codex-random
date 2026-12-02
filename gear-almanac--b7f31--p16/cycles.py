"""Exact arithmetic for periodic event intersections on integer days."""
from dataclasses import dataclass
from math import gcd


@dataclass(frozen=True)
class Rule:
    name: str
    phase: int
    period: int
    source_at: str | None = None

    def __post_init__(self):
        if self.period < 1:
            raise ValueError("周期须为正整数")


@dataclass(frozen=True)
class Alignment:
    phase: int
    period: int

    def window(self, start, stop):
        """Count solutions in the closed interval without enumerating days."""
        if stop < start:
            raise ValueError("窗口终点早于起点")
        first = start + (self.phase - start) % self.period
        if first > stop:
            return 0, None, None
        count = (stop - first) // self.period + 1
        return count, first, first + (count - 1) * self.period


@dataclass(frozen=True)
class Conflict:
    left: Rule
    right: Rule
    divisor: int


def combine(rules):
    """Return the canonical alignment or an incompatible pair of source rules."""
    state = Alignment(0, 1)
    seen = []
    for rule in rules:
        common = gcd(state.period, rule.period)
        delta = rule.phase - state.phase
        if delta % common:
            for prior in seen:
                divisor = gcd(prior.period, rule.period)
                if (rule.phase - prior.phase) % divisor:
                    return Conflict(prior, rule, divisor)
            raise AssertionError("a failed merge must have a pairwise witness")
        reduced = rule.period // common
        # The quotient moduli are coprime. Modulus 1 needs no inverse.
        jump = 0
        if reduced > 1:
            inverse = pow(state.period // common, -1, reduced)
            jump = (delta // common * inverse) % reduced
        state = Alignment(state.phase + state.period * jump, state.period * reduced)
        seen.append(rule)
    return state
