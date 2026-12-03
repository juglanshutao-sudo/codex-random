"""Occurrence seriation algorithms. Truth is absent from both estimators."""
import csv
import random
from dataclasses import dataclass
from fractions import Fraction
from itertools import combinations, permutations


def valid_label(value):
    return bool(value and value.isprintable() and len(value) <= 80)


@dataclass(frozen=True)
class Matrix:
    types: tuple
    rows: dict  # input order, each value is a bit set over type columns

    @classmethod
    def read(cls, path):
        with open(path, encoding="utf-8-sig", newline="") as handle:
            reader = csv.reader(handle, strict=True)
            header = next(reader, [])
            types = tuple(x.strip() for x in header[1:])
            if not 1 <= len(types) <= 128 or not all(map(valid_label, types)) or len(set(types)) != len(types):
                raise ValueError("expected 1–128 unique, nonempty type headers (max 80 printable characters)")
            rows = {}
            for i, line in enumerate(reader, 2):
                if len(line) != len(header):
                    raise ValueError(f"row {i}: expected {len(header)} fields")
                name = line[0].strip()
                if not valid_label(name) or name in rows:
                    raise ValueError(f"row {i}: duplicate or invalid assemblage ID")
                entries = [x.strip() for x in line[1:]]
                if any(x not in ("0", "1") for x in entries):
                    raise ValueError(f"row {i}: expected literal 0 or 1; missing observations require resolution")
                rows[name] = sum((x == "1") << j for j, x in enumerate(entries))
                if len(rows) > 8:
                    raise ValueError("exact solver supports 2–8 assemblages")
        if len(rows) < 2:
            raise ValueError("exact solver supports 2–8 assemblages")
        return cls(types, rows)

    def write(self, path):
        with open(path, "w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(("assemblage", *self.types))
            for name, bits in self.rows.items():
                writer.writerow((name, *(bits >> j & 1 for j in range(len(self.types)))))


def canonical(order):
    order = tuple(order)
    return min(order, order[::-1])


def score(matrix, order):
    gaps = []
    for j in range(len(matrix.types)):
        positions = [i for i, row in enumerate(order) if matrix.rows[row] >> j & 1]
        gaps.append(positions[-1] - positions[0] + 1 - len(positions) if positions else 0)
    return sum(gaps)


def exact(matrix):
    """At each cut, count types present on both sides; sum = sum of type spans."""
    names = sorted(matrix.rows)
    n = len(names)
    full = (1 << n) - 1
    unions = [0] * (full + 1)
    for mask in range(1, full + 1):
        bit = mask & -mask
        unions[mask] = unions[mask ^ bit] | matrix.rows[names[bit.bit_length() - 1]]
    cut = [(unions[s] & unions[full ^ s]).bit_count() for s in range(full + 1)]
    within_type_steps = sum(row.bit_count() for row in matrix.rows.values()) - unions[full].bit_count()
    best, solutions = None, []
    for order in permutations(range(n)):
        if order[0] > order[-1]:
            continue
        mask, value = 0, -within_type_steps
        for idx in order[:-1]:
            mask |= 1 << idx
            value += cut[mask]
        if best is None or value < best:
            best, solutions = value, []
        if value == best:
            solutions.append(tuple(names[idx] for idx in order))
    return best, solutions


def greedy(matrix):
    def similarity(a, b):
        left, right = matrix.rows[a], matrix.rows[b]
        total = (left | right).bit_count()
        return Fraction((left & right).bit_count(), total) if total else Fraction(1)

    names = sorted(matrix.rows)
    _, order = min((-similarity(a, b), (a, b)) for a, b in combinations(names, 2))
    while len(order) < len(names):
        moves = []
        for v in names:
            if v in order:
                continue
            moves.append((-similarity(v, order[0]), canonical((v,) + order)))
            moves.append((-similarity(v, order[-1]), canonical(order + (v,))))
        _, order = min(moves)
    return order


def orient(order, anchor):
    return order if order.index(anchor[0]) < order.index(anchor[1]) else order[::-1]


def order_distance(order, truth):
    rank = {name: i for i, name in enumerate(truth)}
    pairs = list(combinations(order, 2))
    errors = sum(rank[a] > rank[b] for a, b in pairs)
    return min(errors, len(pairs) - errors)


def generate(seed, width, fn, fp, types=12):
    streams = [random.Random(f"occurrence-v1/{seed}/{k}") for k in ("span", "error", "id", "shuffle")]
    spans, errors, ids, shuffle = streams
    n = 7
    anon = [f"S-{v:04X}" for v in ids.sample(range(65536), n)]
    intervals = []
    observations = [0] * n
    for j in range(types):
        length = spans.randint(*( (2, 3) if width == "short" else (4, 6) ))
        start = spans.randrange(n - length + 1)
        intervals.append([start, start + length - 1])
        for i in range(n):
            true = start <= i < start + length
            u = errors.random()
            present = u >= fn if true else u < fp
            observations[i] |= int(present) << j
    indices = list(range(n))
    shuffle.shuffle(indices)
    matrix = Matrix(tuple(f"T{j+1:02}" for j in range(types)), {anon[i]: observations[i] for i in indices})
    return matrix, anon, intervals
