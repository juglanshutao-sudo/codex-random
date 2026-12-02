"""Exact row reduction for one coefficient matrix and several SI components."""
from dataclasses import dataclass
from fractions import Fraction


def scaled_add(left, right, factor):
    """Return a sparse vector equal to left + factor * right."""
    out = dict(left)
    for key, value in right.items():
        total = out.get(key, 0) + factor * value
        if total:
            out[key] = total
        else:
            out.pop(key, None)
    return out


def scale(vector, factor):
    return {key: value * factor for key, value in vector.items() if value * factor}


@dataclass
class Row:
    lhs: dict
    rhs: dict
    proof: dict

    def normalize(self, pivot):
        factor = Fraction(1, self.lhs[pivot])
        self.lhs = scale(self.lhs, factor)
        self.rhs = scale(self.rhs, factor)
        self.proof = scale(self.proof, factor)

    def subtract(self, other, factor):
        self.lhs = scaled_add(self.lhs, other.lhs, -factor)
        self.rhs = scaled_add(self.rhs, other.rhs, -factor)
        self.proof = scaled_add(self.proof, other.proof, -factor)


def reduce_system(names, constraints):
    """Return reduced pivot rows, free names and a machine-checkable conflict."""
    rows = [Row(dict(a), dict(b), {i: Fraction(1)})
            for i, (a, b) in enumerate(constraints)]
    pivots = {}
    for name in names:
        pos = len(pivots)
        found = next((i for i in range(pos, len(rows)) if rows[i].lhs.get(name)), None)
        if found is None:
            continue
        rows[pos], rows[found] = rows[found], rows[pos]
        pivot = rows[pos]
        pivot.normalize(name)
        for row in rows:
            if row is not pivot and name in row.lhs:
                row.subtract(pivot, row.lhs[name])
        pivots[name] = pivot
    conflict = next((r for r in rows[len(pivots):] if r.rhs), None)
    free = [n for n in names if n not in pivots]
    return pivots, free, conflict
