from collections import Counter
from fractions import Fraction
from itertools import combinations, permutations
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from matchings import compare_matchings, matching_counts

ROOT = Path(__file__).resolve().parents[1]


class MatchingStudy(unittest.TestCase):
    def test_small_pool_against_permutation_oracle(self):
        # Shuffle labelled units into adjacent pairs, quotient out pair order/orientation.
        for values in ([2] * 6, [1, 1, 1, 1, 1, 0], [-1, -1, 3, 3, 7, 7]):
            unique = set()
            for perm in permutations(range(6)):
                unique.add(tuple(sorted(tuple(sorted(perm[i:i+2])) for i in range(0, 6, 2))))
            expected = Counter(tuple(sorted(tuple(sorted((values[i], values[j]))) for i, j in matching))
                               for matching in unique)
            self.assertEqual(matching_counts(values), expected)

    def test_binary_seven_reference_and_alpha_one(self):
        alpha = Fraction(1, 20)
        rows, marginals, scores = compare_matchings("case", [0]*7 + [1]*7, [alpha, Fraction(1)])
        fixture = {1: (11025, 0), 3: (66150, 0), 5: (52920, Fraction(1, 16)),
                   7: (5040, Fraction(1, 8))}
        got = {r["unequal_pairs"]: (r["labelled_matchings"], r["balanced_risk"])
               for r in rows if r["alpha"] == alpha}
        self.assertEqual(got, fixture)
        self.assertEqual(marginals[0]["marginal_paired_risk"], Fraction(1, 1716))
        self.assertEqual(marginals[0]["marginal_balanced_risk"], Fraction(25, 858))
        self.assertEqual(marginals[1]["marginal_paired_risk"], 1)
        self.assertEqual(marginals[1]["marginal_balanced_risk"], 1)
        self.assertEqual(sum(r["joint_count"] for r in scores), 135135 * 128)

    def test_independent_multilevel_fixture_and_full_score_law(self):
        values = [0, 0, 1, 1, 1, 3, 4, 6, 7, 9]
        rows, marginals, scores = compare_matchings("review", values, [Fraction(1, 10)])
        class_counts = Counter()
        for row in rows:
            class_counts[row["balanced_risk"]] += row["labelled_matchings"]
        self.assertEqual(class_counts, {0: 405, Fraction(1, 8): 360, Fraction(3, 16): 120,
                                       Fraction(1, 4): 60})
        self.assertEqual(marginals[0]["marginal_balanced_risk"], Fraction(11, 126))
        selected = Counter(2*sum(group) - sum(values) for group in combinations(values, 5))
        self.assertEqual({r["score"]: r["joint_count"] for r in scores},
                         {score: count * 120 for score, count in selected.items()})

    def test_matching_cli_snapshot(self):
        with tempfile.TemporaryDirectory() as output:
            result = subprocess.run([sys.executable, "-B", str(ROOT / "run.py"), "matchings", output],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            for name in ("structures", "marginals", "scores"):
                file = f"matching-{name}.csv"
                self.assertEqual((Path(output) / file).read_bytes(), (ROOT / "evidence" / file).read_bytes())
