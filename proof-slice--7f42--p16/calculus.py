"""Exact sparse VIPR arithmetic. Rows contain normalized nonzero coefficients."""
from dataclasses import dataclass
from fractions import Fraction as Q
from math import ceil, floor


@dataclass
class Row:
    name: str
    sense: str
    rhs: Q
    lhs: dict

    def false(self):
        return not self.lhs and not self.satisfied(Q(0))

    def satisfied(self, value):
        if self.sense == 'G':
            return value >= self.rhs
        if self.sense == 'L':
            return value <= self.rhs
        return value == self.rhs

    def dominates(self, other):
        return self.false() or (self.lhs == other.lhs
            and self.sense in ('E', other.sense) and other.satisfied(self.rhs))

    def describe(self):
        terms = ' + '.join(f'{v}*x[{i}]' for i, v in sorted(self.lhs.items())) or '0'
        sign = {'G': '>=', 'L': '<=', 'E': '='}[self.sense]
        return f'{terms} {sign} {self.rhs}'


def integral_lhs(row, integers):
    return all(i in integers and v.denominator == 1 for i, v in row.lhs.items())


def combine(terms, rounded, integers):
    lhs, rhs, sign = {}, Q(0), 0
    for row, weight in terms:
        direction = {'G': 1, 'E': 0, 'L': -1}[row.sense] * weight
        if direction and sign * direction < 0:
            raise ValueError('weighted inequalities point in opposite directions')
        if direction:
            sign = 1 if direction > 0 else -1
        rhs += row.rhs * weight
        for i, value in row.lhs.items():
            lhs[i] = lhs.get(i, 0) + value * weight
    result = Row('', {1:'G', -1:'L', 0:'E'}[sign], rhs, {i:v for i,v in lhs.items() if v})
    if rounded:
        if not sign or not integral_lhs(result, integers):
            raise ValueError('rounding requires a one-sided row with integral coefficients on integer variables')
        result.rhs = Q(ceil(rhs) if sign > 0 else floor(rhs))
    return result


def split_ok(a, b, integers):
    low, high = (a,b) if a.sense == 'L' else (b,a)
    return (low.sense == 'L' and high.sense == 'G' and low.lhs == high.lhs
            and low.rhs.denominator == 1 and high.rhs == low.rhs + 1
            and integral_lhs(low, integers))
