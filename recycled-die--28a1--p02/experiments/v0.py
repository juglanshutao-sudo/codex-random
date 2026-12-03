"""Standalone enumeration of full-length binary tapes, with stopped suffixes counted."""
import json
from collections import Counter
from fractions import Fraction
from itertools import product
from pathlib import Path


def play(n, tape, recycle):
    if n == 1:
        return 0, 0
    width, code = 1, 0
    for depth, bit in enumerate(tape, 1):
        width *= 2
        code = code * 2 + bit
        if width >= n:
            if code < n:
                return code, depth
            if recycle:
                width -= n
                code -= n
            else:
                width, code = 1, 0
    return None, len(tape)


def trial(n, budget, recycle):
    counts, depths = Counter(), Counter()
    for tape in product(range(2), repeat=budget):
        face, depth = play(n, tape, recycle)
        counts[face] += 1
        if face is not None:
            depths[depth] += 1
    mass = 2 ** budget
    faces = [counts[i] for i in range(n)]
    k = (n - 1).bit_length()
    if recycle:
        expected_tail = Fraction(mass % n, mass)
    elif k:
        expected_tail = Fraction(2 ** k - n, 2 ** k) ** (budget // k)
    else:
        expected_tail = Fraction(0)
    assert len(set(faces)) == 1
    assert sum(faces) + counts[None] == mass
    assert Fraction(counts[None], mass) == expected_tail
    return dict(n=n, budget=budget, mode='fdr' if recycle else 'block',
                face_counts=faces, timeout_count=counts[None], tapes=mass,
                stopped_at_depth=dict(sorted(depths.items())), tail=str(expected_tail))


if __name__ == '__main__':
    cases = json.loads((Path(__file__).resolve().parent / 'v0-input.json').read_text())
    for n, budget in cases:
        for recycle in (False, True):
            print(json.dumps(trial(n, budget, recycle)))
