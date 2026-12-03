import json
from math import isclose
from pathlib import Path
from random import Random
import subprocess
import sys
import unittest
from unittest.mock import patch

from quadrature import Signal, blind_signal, cases, compare

HERE = Path(__file__).resolve().parent


class QuadratureTest(unittest.TestCase):
    def test_joint_blind_spot_and_custom_true_alarm(self):
        r = compare(Signal(0, ((64, 1, 0),)), 32, Random(0), shifts=[0, 1/16, 1/8, 3/16])
        for method in r[:2]:
            self.assertEqual(method.estimate, 1)
            self.assertTrue(method.accepted and method.wrong)
        self.assertLess(r[3].error, 1e-14)
        self.assertTrue(isclose(r[3].diagnostic, 2))
        self.assertFalse(r[3].accepted)

    def test_call_budget_by_observing_evaluations(self):
        signal = Signal(2, ())
        with patch.object(Signal, "at", autospec=True, side_effect=Signal.at) as fn:
            results = compare(signal, 10, Random(0), shifts=[0, 0, 0, 0])
        self.assertEqual(fn.call_count, 20 * 4)
        self.assertTrue(all(r.calls == 20 and r.accepted and r.error == 0 for r in results))

    def test_shift_sign_with_sine(self):
        signal = Signal(0.5, ((8, 0, 1),))
        r = compare(signal, 16, Random(1), shifts=[0, .25, .5, .75])[-1]
        for value, expected in zip(r.means, [.5, 1.5, .5, -.5]):
            self.assertAlmostEqual(value, expected, places=12)

    def test_separate_decision_and_accuracy_thresholds(self):
        signal = Signal(0, ((64, 1, 0),))
        result = compare(signal, 32, Random(1), tolerance=0, error_limit=1)[0]
        self.assertTrue(result.accepted)
        self.assertFalse(result.wrong)

    def test_study_budget_oracle_and_predeclared_criteria(self):
        count = 0
        missed = [0, 0, 0]
        for family, _, signal, seed in cases():
            results = compare(signal, 32, Random(seed))
            count += 1
            for i, r in enumerate(results):
                self.assertEqual(r.calls, 64)
                self.assertLess(r.oracle_delta, 1e-10)
                if family == "low":
                    self.assertTrue(r.accepted and not r.wrong)
                if family == "resonant":
                    missed[i] += r.accepted and r.wrong
            self.assertAlmostEqual(results[0].estimate, results[1].estimate, places=12)
        self.assertEqual(count, 192)
        self.assertEqual(missed[:2], [64, 64])
        self.assertLess(missed[2], missed[0])

    def test_numerical_counterexamples(self):
        for n, k, amplitude in [(18, 65535, 1e10), (4094, 65536, 1e12)]:
            signal = Signal(0, ((k, amplitude, amplitude),))
            for result in compare(signal, n, Random(1)):
                self.assertTrue(result.accepted and not result.wrong, result)

    def test_constructed_blind_spots(self):
        for offsets in ([.17,.26,.32,.98], [0,0,0,0], [.125,.375,.625,.875]):
            signal = Signal.from_record(blind_signal(32, offsets))
            result = compare(signal, 32, Random(1), shifts=offsets)[-1]
            self.assertTrue(result.accepted and result.wrong)
            self.assertAlmostEqual(result.error, 1, places=12)

    def test_bad_input(self):
        for record in [
            {"constant": 0, "terms": [[0, 0, 1]]},
            {"constant": 0, "terms": [[3, 0, 1], [3, 1, 0]]},
            {"constant": 0, "terms": [[True, 0, 0]]},
            {"constant": float("nan"), "terms": []},
            {"constant": 4, "terms": [[3, "1", 0]]},
            {"constant": 0, "terms": [], "extra": "typo"},
        ]:
            with self.subTest(record=record), self.assertRaises(ValueError):
                Signal.from_record(record)
        for n, tol, shifts in [(5, .01, None), (2, -.01, None), (4, .01, [0, 1, 0, 0])]:
            with self.subTest(n=n), self.assertRaises(ValueError):
                compare(Signal(0, ()), n, Random(1), tolerance=tol, shifts=shifts)

    def test_cli_json_and_error(self):
        cmd = [sys.executable, str(HERE / "alias_lab.py"), "inspect",
               str(HERE / "examples/common-blind.json")]
        valid = subprocess.run(cmd + ["--json"], capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(valid.stdout)["results"][0]["estimate"], 1)
        invalid = subprocess.run(cmd + ["--n", "3"], capture_output=True, text=True)
        self.assertEqual(invalid.returncode, 2)
        self.assertIn("偶数", invalid.stderr)


if __name__ == "__main__":
    unittest.main()
