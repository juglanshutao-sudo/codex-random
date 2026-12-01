"""Finite discrete HMM likelihoods. Probabilities are normalized integer weights."""
from dataclasses import dataclass
from decimal import Decimal, localcontext, MAX_EMAX, MIN_EMIN
from fractions import Fraction
from itertools import product
import json
import math
import sys
from pathlib import Path

METHODS = ('raw', 'scaled', 'log')
LAYOUTS = ('full', 'nonzero')
ZERO = float('-inf')


def normalize(row):
    if not isinstance(row, list) or not row or any(type(w) is not int or w < 0 for w in row):
        raise ValueError('each row must be a nonempty list of nonnegative integer weights')
    total = sum(row)
    if not total:
        raise ValueError('a row cannot have zero total weight')
    values = tuple(Fraction(w, total) for w in row)
    if any(p and not float(p) for p in values):
        raise ValueError('a positive input probability rounds to zero in binary64')
    return values


class Model:
    def __init__(self, initial, transition, emission):
        self.pi = normalize(initial)
        n = len(self.pi)
        if any(not isinstance(rows, list) or len(rows) != n for rows in (transition, emission)):
            raise ValueError('each matrix needs one row per state')
        self.a = tuple(normalize(r) for r in transition)
        self.b = tuple(normalize(r) for r in emission)
        self.symbols = len(self.b[0])
        if any(len(r) != n for r in self.a) or any(len(r) != self.symbols for r in self.b):
            raise ValueError('matrix dimensions do not match')

    @classmethod
    def load(cls, path):
        data = json.loads(Path(path).read_text(encoding='utf8'))
        if not isinstance(data, dict) or set(data) != {'initial', 'transition', 'emission'}:
            raise ValueError('model needs initial, transition, and emission')
        return cls(**data)

    def check(self, seq):
        if any(type(s) is not int or not 0 <= s < self.symbols for s in seq):
            raise ValueError(f'symbols must be integer indices in [0,{self.symbols})')


def input_log(p):
    """Log of an exact normalized weight, rounded only at a suitable scale."""
    if not p:
        return ZERO
    if 2 * p.numerator >= p.denominator:
        # The complementary mass can survive even when float(p) is exactly 1.
        return math.log1p(-float(1 - p))
    rounded = float(p)
    if rounded < sys.float_info.min:
        # A subnormal probability may lose almost all its relative precision.
        with localcontext(prec=80, Emin=MIN_EMIN, Emax=MAX_EMAX):
            return float(dec(p).ln())
    return math.log(rounded)


def logsum(values):
    largest = max(values, default=ZERO)
    if largest == ZERO:
        return ZERO
    best = values.index(largest)
    others = (math.exp(x - largest) for i, x in enumerate(values) if i != best)
    return largest + math.log1p(math.fsum(others))


@dataclass(frozen=True)
class Outcome:
    logp: float
    steps: int
    edges: int

    def as_json(self):
        return {'log_likelihood': None if self.logp == ZERO else self.logp,
                'numeric_zero': self.logp == ZERO, 'steps_evaluated': self.steps,
                'transition_terms': self.edges}


def forward(model, seq, method, layout='nonzero'):
    model.check(seq)
    if method not in METHODS or layout not in LAYOUTS:
        raise ValueError('invalid method or transition layout')
    if not seq:
        return Outcome(0.0, 0, 0)
    n = len(model.pi)
    logarithmic = method == 'log'
    cast = input_log if logarithmic else float
    initial = [cast(p) for p in model.pi]
    emission = [[cast(p) for p in row] for row in model.b]
    columns = [[(i, cast(model.a[i][j])) for i in range(n)
                if layout == 'full' or model.a[i][j]] for j in range(n)]
    edges = 0
    step_terms = sum(map(len, columns))
    scales = []
    alpha = initial
    for step, symbol in enumerate(seq, 1):
        if step > 1:
            if logarithmic:
                alpha = [logsum([alpha[i] + w for i, w in column]) for column in columns]
            else:
                alpha = [math.fsum(alpha[i] * w for i, w in column) for column in columns]
            edges += step_terms
        if logarithmic:
            alpha = [a + row[symbol] for a, row in zip(alpha, emission)]
            if max(alpha) == ZERO:
                return Outcome(ZERO, step, edges)
        else:
            alpha = [a * row[symbol] for a, row in zip(alpha, emission)]
            total = math.fsum(alpha)
            if total == 0:
                return Outcome(ZERO, step, edges)
            if method == 'scaled':
                alpha = [a / total for a in alpha]
                scales.append(math.log(total))
    if logarithmic:
        answer = logsum(alpha)
    elif method == 'scaled':
        answer = math.fsum(scales)
    else:
        answer = math.log(math.fsum(alpha))
    return Outcome(answer, len(seq), edges)


def exact_paths(model, seq):
    model.check(seq)
    if not seq:
        return Fraction(1)
    count = 1
    for _ in seq:
        count *= len(model.pi)
        if count > 100_000:
            raise ValueError('exhaustive oracle limited to 100000 paths')
    total = Fraction(0)
    for path in product(range(len(model.pi)), repeat=len(seq)):
        p = model.pi[path[0]] * model.b[path[0]][seq[0]]
        for t in range(1, len(seq)):
            p *= model.a[path[t-1]][path[t]] * model.b[path[t]][seq[t]]
        total += p
    return total


def dec(p):
    return Decimal(p.numerator) / Decimal(p.denominator)


def fraction_log(p):
    with localcontext(prec=80):
        return float(dec(p).ln()) if p else ZERO


def decimal_log(model, seq, precision=80):
    model.check(seq)
    if not seq:
        return 0.0
    with localcontext(prec=precision, Emin=MIN_EMIN, Emax=MAX_EMAX):
        transition = [[dec(p) for p in row] for row in model.a]
        emission = [[dec(p) for p in row] for row in model.b]
        alpha = [dec(p)*row[seq[0]] for p, row in zip(model.pi, emission)]
        for s in seq[1:]:
            # Scatter from each source. Binary64 solvers gather by destination.
            predicted = [Decimal(0)] * len(alpha)
            for mass, row in zip(alpha, transition):
                for j, prob in enumerate(row):
                    predicted[j] += mass * prob
            alpha = [a*row[s] for a, row in zip(predicted, emission)]
        total = sum(alpha)
        return float(total.ln()) if total else ZERO
