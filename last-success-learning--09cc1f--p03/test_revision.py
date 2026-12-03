"""Independent definitions of paper thresholds and exact training/test performance."""
import itertools
import json
import math
import shutil
import tempfile
import unittest
from pathlib import Path

from audit_results import audit, audit_hypothesis
from experiment import run
from extension import EPSILONS, boundary_cases, exact_paper_score, paper_thresholds, validate_epsilons

ROOT = Path(__file__).resolve().parent


def direct_threshold(history, e):
    return next(i for i in range(len(history[0]))
                if sum(not any(bits[i+1:]) for bits in history) / len(history) >= 1 / math.e + e)


class RevisionTests(unittest.TestCase):
    def test_reject_forged_registered_verdict(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "copied"
            shutil.copytree(ROOT / "results/full", base)
            f = base / "hypothesis.json"
            data = json.loads(f.read_text())
            data.update(verdict="no_directional_reversal", confirming_budgets=[])
            f.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, "verdict"):
                audit(base)

    def test_corrected_interval_and_gate_are_independently_checked(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            run(base, (48,), ("ramp",), (4,), 2, 1, 77)
            self.assertEqual(audit(base)["verified_verdict"], "outside_registered_design")
            path = base / "hypothesis.json"
            original = path.read_text()
            for field in ("difference", "low", "high", "family_alpha", "confirming_budgets",
                          "directional_budgets", "approximate_normal_critical_value"):
                obj = json.loads(original)
                if field in ("low", "high", "difference"):
                    obj["contrasts"][0][field] += .01
                else:
                    obj[field] = "altered"
                path.write_text(json.dumps(obj))
                with self.assertRaisesRegex(ValueError, field):
                    audit(base)

    def test_threshold_matches_every_suffix_and_includes_equality(self):
        trajectories = list(itertools.product(range(2), repeat=3))
        for history in itertools.product(trajectories, repeat=2):
            epsilons = (*EPSILONS, .5 - 1 / math.e)
            actual = paper_thresholds(history, epsilons)
            for e in epsilons:
                self.assertEqual(actual[e], direct_threshold(history, e))

    def test_exact_score_by_enumerating_training_and_test_paths(self):
        for ps in ([0., 1., 0.], [.01, .2, .75]):
            paths = list(itertools.product(range(2), repeat=len(ps)))
            weights = {bits: math.prod(p if bit else 1-p for p,bit in zip(ps,bits)) for bits in paths}
            for m in (1, 2, 3):
                for e in EPSILONS:
                    value = 0.0
                    for history in itertools.product(paths, repeat=m):
                        t = direct_threshold(history, e)
                        win = sum(w for bits, w in weights.items() if sum(bits[t:]) == 1)
                        value += math.prod(weights[bits] for bits in history) * win
                    self.assertAlmostEqual(value, exact_paper_score(ps, m, e), places=12)

    def test_outside_theorem_boundary_cases(self):
        for row in boundary_cases(EPSILONS):
            self.assertAlmostEqual(row["odds_win"], row["dp_win"], places=14)
            self.assertLessEqual(row["exact_multisample_win"], row["dp_win"] + 1e-14)
            if row["case"] == "zero":
                self.assertEqual((row["no_success"], row["exact_multisample_win"]), (1.,0.))
            if row["case"] == "rare":
                self.assertAlmostEqual(row["no_success"], (1-.002)**8)
                self.assertAlmostEqual(row["dp_win"], 8*.002*(1-.002)**7)
            if row["case"] == "certain_last":
                self.assertEqual(row["exact_multisample_win"], 1.)

    def test_invalid_sensitivity_parameters(self):
        for bad in ([], [0], [.5], [-.2], [float("nan")], [.1,.1]):
            with self.assertRaises(ValueError):
                validate_epsilons(bad)


if __name__ == "__main__":
    unittest.main()
