"""A position map stores the destination of each source, indexed from zero."""
from dataclasses import dataclass
from math import lcm
from functools import reduce
import re


def identity(n):
    return tuple(range(n))


def then(p, q):
    return tuple(q[dest] for dest in p)


def rings(p):
    seen = set()
    for first in range(len(p)):
        if first in seen:
            continue
        ring, slot = [], first
        while slot not in seen:
            seen.add(slot)
            ring.append(slot)
            slot = p[slot]
        yield ring


def power(p, exponent):
    out = list(p)
    for ring in rings(p):
        for i, src in enumerate(ring):
            out[src] = ring[(i + exponent) % len(ring)]
    return tuple(out)


def notation(p):
    return ' > '.join('(' + ' '.join(str(i + 1) for i in ring) + ')'
                      for ring in rings(p) if len(ring) > 1) or '()'


def apply(p, row):
    out = list(row)
    for src, dst in enumerate(p):
        out[dst] = row[src]
    return tuple(out)


class Parser:
    pattern = re.compile(r'flip|[0-9]+|[-+():>\[\]^]|\s+|.')

    def __init__(self, text, n):
        if not isinstance(text, str) or not 1 <= len(text) <= 300:
            raise ValueError('move must contain 1–300 characters')
        self.tokens = [m.group() for m in self.pattern.finditer(text) if not m.group().isspace()]
        self.i, self.n = 0, n

    def peek(self):
        return self.tokens[self.i] if self.i < len(self.tokens) else ''

    def take(self, token):
        if self.peek() != token:
            raise ValueError(f'expected {token!r} at token {self.i + 1}, found {self.peek()!r}')
        self.i += 1

    def number(self):
        token = self.peek()
        if not token.isascii() or not token.isdecimal():
            raise ValueError(f'expected integer at token {self.i + 1}')
        self.i += 1
        return int(token)

    def slot(self):
        i = self.number()
        if not 1 <= i <= self.n:
            raise ValueError(f'position {i} outside 1..{self.n}')
        return i - 1

    def term(self):
        out = list(identity(self.n))
        if self.peek() == '[':
            self.take('[')
            out = self.sequence()
            self.take(']')
        elif self.peek() == 'flip':
            self.take('flip')
            self.take('(')
            low = self.slot()
            self.take(':')
            high = self.slot()
            self.take(')')
            if high < low:
                raise ValueError('flip bounds must ascend')
            out[low:high + 1] = reversed(out[low:high + 1])
        else:
            self.take('(')
            indices = []
            while self.peek() != ')':
                indices.append(self.slot())
            self.take(')')
            if len(indices) != len(set(indices)):
                raise ValueError('position repeated in one cycle')
            for src, dst in zip(indices, indices[1:] + indices[:1]):
                out[src] = dst
        if self.peek() == '^':
            self.take('^')
            sign = self.peek()
            if sign in ('-', '+'):
                self.take(sign)
            return power(out, self.number() * (-1 if sign == '-' else 1))
        return tuple(out)

    def sequence(self):
        value = self.term()
        while self.peek() == '>':
            self.take('>')
            value = then(value, self.term())
        return value

    def parse(self):
        result = self.sequence()
        if self.peek():
            raise ValueError(f'unexpected {self.peek()!r} at token {self.i + 1} (compose with >)')
        return result


@dataclass(frozen=True)
class Row:
    i: int
    stage: int
    before: tuple
    after: tuple


def compile_rows(moves, limit=240):
    first = identity(len(moves[0]))
    macro = reduce(then, moves, first)
    period = lcm(*(len(ring) for ring in rings(macro)))
    total = period * len(moves)
    if total > limit:
        raise ValueError(f'full orbit is {period} passes × {len(moves)} stages = {total} rows; limit {limit}')
    row, rows = first, []
    for i in range(total):
        stage = i % len(moves)
        after = apply(moves[stage], row)
        rows.append(Row(i, stage, row, after))
        row = after
    if row != first:
        raise RuntimeError('closure invariant failed')
    return period, rows
