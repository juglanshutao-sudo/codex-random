"""Small exact-branch audit against independent complex-amplitude operations."""
from fractions import Fraction
from itertools import combinations
from math import sqrt
from pathlib import Path
from random import Random
import unittest

from notebook import replay

EXAMPLES = Path(__file__).resolve().parents[1] / 'examples'


def evolve(vector, gate, qs):
    mask = 1 << qs[0]
    if gate == 'H':
        return [(vector[i ^ mask] - vector[i]) / sqrt(2) if i & mask else
                (vector[i] + vector[i ^ mask]) / sqrt(2) for i in range(len(vector))]
    if gate == 'S':
        return [v * (1j if i & mask else 1) for i, v in enumerate(vector)]
    target = 1 << qs[1]
    return [vector[i ^ target] if i & mask else vector[i] for i in range(len(vector))]


def project(vector, q, outcome):
    filtered = [v if (i >> q) & 1 == outcome else 0j for i, v in enumerate(vector)]
    prob = sum(abs(v) ** 2 for v in filtered)
    return prob, [v / sqrt(prob) for v in filtered] if prob > 1e-12 else None


def check_state(check, generators, vector):
    n = len(generators)
    words = [row[1:] for row in generators]
    # Pairwise commutation: count distinct nonidentity letters at each position.
    for a, b in combinations(words, 2):
        check(sum(x != y and 'I' not in (x, y) for x, y in zip(a, b)) % 2 == 0)
    # For small n check every non-empty subset for linear independence.
    ids = {'I': 0, 'X': 1, 'Y': 2, 'Z': 3}
    packed = [sum(ids[ch] << (2*q) for q, ch in enumerate(word)) for word in words]
    span = {0}
    for row in packed:
        check(row not in span)
        span |= {value ^ row for value in span}

    for label, word in zip(generators, words):
        check(label[0] in '+-' and len(word) == n)
        mapped = [0j] * len(vector)
        for i, v in enumerate(vector):
            dest = i
            coeff = 1 if label[0] == '+' else -1
            for q, ch in enumerate(word):
                if ch == 'Y':
                    coeff *= -1j if i & (1 << q) else 1j
                if ch == 'Z' and i & (1 << q):
                    coeff *= -1
                if ch in 'XY':
                    dest ^= 1 << q
            mapped[dest] += coeff * v
        check(max(abs(a-b) for a, b in zip(mapped, vector)) < 1e-9)


def audit(source, counts):
    def check(result):
        if not result:
            raise AssertionError(f'oracle disagreement along {path!r}\n{source}')

    paths = ['']
    total = Fraction(0)
    while paths:
        path = paths.pop()
        report = replay(source, path)
        vector = [1+0j] + [0j] * ((1 << report['qubits']) - 1)
        joint = Fraction(1)
        check_state(check, report['initial'], vector)
        for step in report['steps']:
            counts['step_checks'] += 1
            if step['op'] == 'M':
                q, = step['qubits']
                projected = [project(vector, q, k) for k in (0, 1)]
                for k, (prob, _) in enumerate(projected):
                    p = Fraction(step['conditional'].get(str(k), '0'))
                    check(abs(prob - float(p)) < 1e-9)
                if 'branches' in step:
                    for branch in step['branches']:
                        k = branch['outcome']
                        check_state(check, branch['generators'], projected[k][1])
                        check(Fraction(branch['joint']) == joint / 2)
                        paths.append(branch['choice'])
                    continue
                k = step['outcome']
                joint *= Fraction(step['conditional'][str(k)])
                vector = projected[k][1]
            else:
                vector = evolve(vector, step['op'], step['qubits'])
            check_state(check, step['generators'], vector)
            check(Fraction(step['joint']) == joint)
        check(Fraction(report['joint']) == joint)
        if report['status'] == 'complete':
            total += joint
            counts['leaves'] += 1
    check(total == 1)


def circuits():
    for filename in sorted(EXAMPLES.glob('*.circuit')):
        yield filename.read_text()
    rng = Random(902891)
    for trial in range(96):
        n = 1 + trial % 4
        lines = [f'QUBITS {n}']
        for index in range(16):
            q = rng.randrange(n)
            if index % 4 == 3:
                lines.append(f'M {q}')
            elif n > 1 and rng.random() < .4:
                t = rng.choice([other for other in range(n) if other != q])
                lines.append(f'CNOT {q} {t}')
            else:
                lines.append(f'{rng.choice(("H", "S"))} {q}')
        yield '\n'.join(lines)


class Oracle(unittest.TestCase):
    def test_all_branches_and_generators(self):
        counts = {'circuits': 0, 'leaves': 0, 'step_checks': 0}
        for source in circuits():
            audit(source, counts)
            counts['circuits'] += 1
        print(f"statevector audit (seed 902891): {counts}", flush=True)


if __name__ == '__main__':
    unittest.main()
