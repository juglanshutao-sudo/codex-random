import unittest

from rank import analyze, verify, validate_matrix


class HandExamples(unittest.TestCase):
    def test_same_support(self):
        for matrix, expected in [([[1, 1], [1, 1]], 1), ([[1, 1], [1, 2]], 2)]:
            result = analyze(matrix, 2, 5)
            self.assertEqual(result["structural_rank"], 2)
            self.assertEqual(result["field_rank"], expected)
            verify(result)

    def test_rectangular(self):
        result = analyze([[1, 0, 0], [2, 0, 0], [0, 1, 1]], 3, 5)
        self.assertEqual((result["structural_rank"], result["field_rank"]), (2, 2))
        verify(result)

    def test_composite(self):
        with self.assertRaises(ValueError):
            validate_matrix([[1]], 1, 4)


def minors_oracle(matrix, ncols, p):
    """Leibniz expansions of all square submatrices, no row operations."""
    from itertools import combinations, permutations
    from math import prod
    for size in range(min(len(matrix), ncols), 0, -1):
        for rows in combinations(range(len(matrix)), size):
            for cols in combinations(range(ncols), size):
                determinant = 0
                for perm in permutations(range(size)):
                    inversions = sum(perm[i] > perm[j] for i in range(size) for j in range(i+1, size))
                    determinant += (-1)**inversions * prod(matrix[r][cols[perm[i]]] for i, r in enumerate(rows))
                if determinant % p:
                    return size
    return 0


class Witnesses(unittest.TestCase):
    def test_all_three_by_three_binary_patterns(self):
        from itertools import permutations, product
        for bits in product(range(2), repeat=9):
            rows = [list(bits[i:i+3]) for i in (0, 3, 6)]
            matching_bound = max(sum(rows[i][col] for i, col in enumerate(perm))
                                 for perm in permutations(range(3)))
            for p in (2, 3):
                report = analyze(rows, 3, p)
                self.assertEqual(report["structural_rank"], matching_bound)
                self.assertEqual(report["field_rank"], minors_oracle(rows, 3, p))
                verify(report)

    def test_rectangles_and_zeros(self):
        for rows, ncols in [([], 0), ([], 3), ([[], []], 0), ([[0], [0]], 1),
                             ([[0, 2, 1], [1, 0, 1]], 3), ([[5, -1], [1, 0], [-2, 3]], 2)]:
            report = analyze(rows, ncols, 5)
            self.assertEqual(report["field_rank"], minors_oracle(rows, ncols, 5))
            verify(report)

    def test_reject_tampering(self):
        from copy import deepcopy
        base = analyze([[1, 1], [1, 1]], 2, 5)
        for key, replacement in [
            ("matching", [[0, 0], [0, 1]]), ("cover", {"rows": [0], "cols": [0]}),
            ("right_kernel", [[0, 1]]), ("field_rank", 2), ("minor_cols", [3]),
            ("structural_rank", False)
        ]:
            changed = deepcopy(base)
            changed[key] = replacement
            with self.subTest(key=key), self.assertRaises(ValueError):
                verify(changed)

    def test_contract(self):
        for rows, cols, p in [([[1.5]], 1, 5), ([[True]], 1, 5), ([[1], []], 1, 5),
                              ([], -1, 5), ([[1]], 1, 1)]:
            with self.assertRaises(ValueError):
                analyze(rows, cols, p)
        self.assertEqual(analyze([[5]], 1, 5)["structural_rank"], 0)

    def test_saved_samples_match_masks_and_rank(self):
        import csv
        import gzip
        from pathlib import Path
        from study import SUPPORTS
        directory = Path(__file__).resolve().parent / "evidence"
        with gzip.open(directory / "samples.csv.gz", "rt") as file:
            checked = 0
            for row in csv.DictReader(file):
                if int(row["trial"]) not in (0, 127, 255):
                    continue
                p = int(row["prime"])
                values = list(map(int, row["nonzero_values_row_major"].split()))
                mask = SUPPORTS[row["support"]]
                self.assertEqual(len(values), sum(sum(r) for r in mask))
                self.assertTrue(all(0 < v < p for v in values))
                it = iter(values)
                matrix = [[next(it) if edge else 0 for edge in m] for m in mask]
                self.assertEqual(minors_oracle(matrix, 4, p), int(row["field_rank"]))
                checked += 1
        self.assertEqual(checked, 144)


class FieldDependence(unittest.TestCase):
    def test_binary_full_pattern_cannot_reach_matching_bound(self):
        from itertools import product
        ranks = set()
        for a, b, c, d in product(range(1, 2), repeat=4):
            report = analyze([[a, b], [c, d]], 2, 2)
            verify(report)
            self.assertEqual(report["structural_rank"], 2)
            ranks.add(report["field_rank"])
        self.assertEqual(ranks, {1})
