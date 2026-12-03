"""Independent exact-arithmetic checks on the binary64 model and each saved state."""
from fractions import Fraction
import math

import numpy as np


def rational(x):
    return Fraction.from_float(float(x))


def outward(value, upper):
    """Smallest enclosing binary64 endpoint on the requested side."""
    approx = float(value)
    if upper and rational(approx) < value:
        return math.nextafter(approx, math.inf)
    if not upper and rational(approx) > value:
        return math.nextafter(approx, -math.inf)
    return approx


def solve_exact(matrix, source):
    augmented = [list(row) + [v] for row, v in zip(matrix, source)]
    n = len(source)
    for col in range(n):
        pivot = next(i for i in range(col, n) if augmented[i][col])
        augmented[col], augmented[pivot] = augmented[pivot], augmented[col]
        base = augmented[col]
        for i in range(col+1, n):
            row = augmented[i]
            ratio = row[col] / base[col]
            if ratio:
                row[col:] = [a-ratio*b for a, b in zip(row[col:], base[col:])]
    solution = [Fraction(0)] * n
    for i in reversed(range(n)):
        row = augmented[i]
        solution[i] = (row[-1]-sum(row[j]*solution[j] for j in range(i+1, n)))/row[i]
    return solution


class Certificate:
    """Exact dyadic residuals; exact small oracle or certified larger-model enclosure."""
    def __init__(self, F, rho, emission):
        self.source = [rational(e) for e in emission]
        transfer = [[rational(r)*rational(v) for v in row] for row, r in zip(F, rho)]
        self.q = max(map(sum, transfer))
        if self.q >= 1:
            raise ValueError("exact row sums must give a contraction")
        A = [[int(i==j)-value for j, value in enumerate(row)] for i, row in enumerate(transfer)]
        self.scale = max(max(v.denominator for row in A for v in row), max(e.denominator for e in self.source))
        self.coeffs = [[(j, int(v*self.scale)) for j, v in enumerate(row) if v] for row in A]
        self.emission_int = [int(e*self.scale) for e in self.source]
        numeric = np.array(A, dtype=float)
        self.condition = float(np.linalg.cond(numeric, np.inf))
        if not math.isfinite(self.condition):
            self.condition = None
        if len(F) <= 12:
            self.kind = "exact_rational_elimination"
            self.reference = solve_exact(A, self.source)
            self.radius = Fraction(0)
        else:
            self.kind = "residual_certified_reference_interval"
            try:
                approximation = np.linalg.solve(numeric, emission)
                if not np.isfinite(approximation).all():
                    raise ValueError("nonfinite approximate reference")
            except (ValueError, np.linalg.LinAlgError, FloatingPointError):
                approximation = np.zeros(len(F))
            self.reference = [rational(v) for v in approximation]
            self.radius = self.residual(self.reference)/(1-self.q)

    def residual(self, state):
        # Binary64 values are dyadic; use one shared power-of-two denominator.
        scale = max(v.denominator for v in state)
        x = [int(v*scale) for v in state]
        numerator = max(abs(e*scale - sum(w*x[j] for j, w in row))
                        for e, row in zip(self.emission_int, self.coeffs))
        return Fraction(numerator, self.scale*scale)

    def assess(self, x, target):
        state = [rational(v) for v in x]
        res = self.residual(state)
        bound = res/(1-self.q)
        distance = max(abs(a-b) for a,b in zip(state, self.reference))
        lo = max(Fraction(0), distance-self.radius)
        hi = min(bound, distance+self.radius)
        decision = "hit" if hi <= target else "miss" if lo > target else "undetermined"
        return dict(residual_inf=float(res), residual_exact=str(res), bound_inf=outward(bound, True),
                    error_inf=float(distance) if self.radius == 0 else None,
                    error_lower=outward(lo, False), error_upper=outward(hi, True),
                    true_decision=decision, bound_hit=bound<=target, residual_hit=res<=target)

    def metadata(self):
        display = [float(x) for x in self.reference]
        display_res = self.residual([rational(x) for x in display])
        return dict(reference=display, oracle_kind=self.kind, reference_radius=outward(self.radius, True),
                    reference_exact=[str(x) for x in self.reference] if self.radius==0 else None,
                    oracle_residual=float(display_res), condition_inf=self.condition,
                    q=float(self.q), q_exact=str(self.q))
