from fractions import Fraction
from itertools import product
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

from pairflip import histograms, profile, rejection_rates
from v0_witness import literal_counts


ROOT = Path(__file__).resolve().parents[1]


class ExactStudy(unittest.TestCase):
    def test_all_small_binary_pools(self):
        for scores in product((-1, 2), repeat=6):
            pairs = list(zip(scores[::2], scores[1::2]))
            self.assertEqual(histograms(pairs), literal_counts(pairs))

    def test_signed_nonbinary_scores_and_ties(self):
        for pairs in ([[-9, 5], [0, 0], [12, -2]], [[8, -3]], [[1, 1]] * 4):
            self.assertEqual(histograms(pairs), literal_counts(pairs))

    def test_paired_size_bound_at_every_attainable_p(self):
        pairs = [[-3, 0], [2, 8], [7, -1], [5, 5], [2, 4]]
        rows = profile(pairs)
        for row in rows:
            if not row["paired_reachable"]:
                continue
            alpha = row["paired_p"]
            self.assertLessEqual(rejection_rates(rows, alpha)["paired_risk"], alpha)

    def test_inclusive_tail_and_cutoff(self):
        rows = profile([[0, 1]] * 7)
        row = next(row for row in rows if row["score"] == 5)
        self.assertEqual(row["paired_p"], Fraction(1, 8))
        self.assertEqual(row["balanced_p"], Fraction(25, 858))
        self.assertEqual(rejection_rates(rows, Fraction(1, 8))["paired_risk"], Fraction(1, 8))
        tied = profile([[2, 2]] * 3)
        self.assertEqual(tied[0]["paired_p"], 1)
        self.assertEqual(rejection_rates(tied, Fraction(1, 20))["balanced_risk"], 0)

    def test_unreachable_score_has_tail_counts_but_no_observed_p(self):
        rows = profile([[0, 0]] * 3 + [[0, 1]] + [[1, 1]] * 3)
        row = next(row for row in rows if row["score"] == 7)
        self.assertFalse(row["paired_reachable"])
        self.assertEqual((row["paired_tail"], row["balanced_tail"]), (0, 2))
        self.assertIsNone(row["paired_p"])
        self.assertIsNone(row["balanced_p"])

    def test_all_tied_at_alpha_one(self):
        rows = profile([[5, 5]] * 7)
        self.assertEqual(rejection_rates(rows, Fraction(1)), {"paired_risk": 1, "balanced_risk": 1})

    def run_cli(self, *args):
        return subprocess.run([sys.executable, "-B", str(ROOT / "run.py"), *args],
                              capture_output=True, text=True)

    def test_observation_and_evidence_rebuild(self):
        observation = self.run_cli("inspect", str(ROOT / "examples/observation.json"))
        self.assertEqual(observation.returncode, 0, observation.stderr)
        self.assertEqual(observation.stdout, (ROOT / "evidence/demo.json").read_text())
        with tempfile.TemporaryDirectory() as directory:
            study = self.run_cli("study", directory)
            self.assertEqual(study.returncode, 0, study.stderr)
            for name in ("distribution.csv", "risk.csv"):
                self.assertEqual((Path(directory) / name).read_bytes(),
                                 (ROOT / "evidence" / name).read_bytes())

    def test_cli_rejects_invalid_observations(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "case.json"
            for example in ({"pairs": []}, {"pairs": [[True, 1]], "treated": ["L"]},
                            {"pairs": [[0, 1]], "treated": []}):
                path.write_text(json.dumps(example))
                result = self.run_cli("inspect", str(path))
                self.assertEqual(result.returncode, 2)
                self.assertNotIn("Traceback", result.stderr)
