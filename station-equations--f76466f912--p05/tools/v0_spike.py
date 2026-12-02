"""Independent small-grid experiment: each closed segment contributes its endpoints."""
from itertools import product

cases = checks = 0
for first_sign, middle_sign, last_sign in product((-1, 1), repeat=3):
    for middle, last in product((-2, 0, 2, 4), repeat=2):
        segments = [(0, 3, 0, first_sign), (3, 5, middle, middle_sign),
                    (5, 9, last, last_sign)]
        # Construct the oracle by walking labelled positions, including both sides.
        labelled = {}
        for lo, hi, start, sign in segments:
            for raw in range(lo, hi + 1):
                labelled.setdefault(start + (raw - lo) * sign, set()).add(raw)
        for marker in range(-12, 13):
            found = set()
            for lo, hi, start, sign in segments:
                possible = lo + (marker - start) * sign
                if lo <= possible <= hi:
                    found.add(possible)
            assert found == labelled.get(marker, set())
            checks += 1
        cases += 1
print(f"Closed segment inverse vs unit walk: {cases} alignments, {checks} labels matched.")
print("Equal BK/AH deduplicate by physical position; keep each section witness.")
