"""Regression cases for the predeclared per-start ordering."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from study_r1 import compare, paired_results


class StudyPairingTests(unittest.TestCase):
    def test_finish_on_last_step_beats_truncation(self):
        self.assertEqual(compare(dict(goal=True, steps=200), dict(goal=False, steps=200)), "win")
        self.assertEqual(compare(dict(goal=False, steps=200), dict(goal=True, steps=200)), "loss")

    def test_opposite_results_with_equal_aggregate_counts(self):
        protocol = dict(seeds=[11], budgets=[0], starts=[-.58, -.50, -.42])
        def rows(goals):
            return [dict(trial=i, start=start, goal=g, stop="goal" if g else "limit",
                         steps=180 if g else 200) for i, (start, g) in enumerate(zip(protocol["starts"], goals))]
        warm = rows([True, False, False])
        cold = rows([False, True, False])
        groups = {("warm", 11, 0): warm, ("cold", 11, 0): cold,
                  ("zero-shot", 11, 0): warm, ("rule", "", 0): cold}
        pairs, counts = paired_results(groups, protocol)
        self.assertEqual([r["outcome"] for r in pairs[:3]], ["win", "loss", "tie"])
        self.assertEqual([counts[0][k] for k in ("wins", "ties", "losses")], [1, 1, 1])
        self.assertEqual(counts[1]["ties"], 3)
        groups["cold", 11, 0] = cold[::-1]
        with self.assertRaises(ValueError):
            paired_results(groups, protocol)

    def test_two_successes_use_steps(self):
        self.assertEqual(compare(dict(goal=True, steps=87), dict(goal=True, steps=90)), "win")
        self.assertEqual(compare(dict(goal=True, steps=91), dict(goal=True, steps=90)), "loss")
        self.assertEqual(compare(dict(goal=True, steps=90), dict(goal=True, steps=90)), "tie")
