"""Regressions for public API types and large-score projections."""
import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path
import unittest

import numpy as np

from boundary import FEATURES, MARGIN, TOL, Model, alternative, load_json, raw_input
from check_sweep import reference
from wine_data import data


class ReviewRegressions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.state = load_json("evidence/wine-model.json")
        cls.model = Model(cls.state)
        cls.x, _ = data()

    def test_types_before_numeric_promotion(self):
        raw = dict(zip(FEATURES, self.x[25]))
        for column in ("alcohol", "ash", "proline"):
            mixed = dict(raw, **{column: True})
            with self.subTest(column=column), self.assertRaises(ValueError):
                raw_input(mixed)
        for key in ("weights", "mean", "scale", "low", "high", "bias"):
            state = copy.deepcopy(self.state)
            values = state[key][1] if key == "weights" else state[key]
            values[1] = True
            with self.subTest(key=key), self.assertRaises(ValueError):
                Model(state)
        for invalid in (True, 1.0, np.bool_(True)):
            with self.subTest(label=invalid), self.assertRaises(ValueError):
                Model(dict(self.state, classes=[invalid, 2, 3]))
        valid = Model(dict(self.state, classes=np.array([1, 2, 3], dtype=np.int64)))
        self.assertEqual(valid.predict(np.array(self.x[25], dtype=np.float32)), 1)

    def test_alternative_validates_integer_indices(self):
        raw = self.x[130]
        self.assertEqual(self.model.predict(raw), 3)
        for label in (True, 1., 0, 4, np.bool_(True)):
            with self.subTest(label=label), self.assertRaises(ValueError):
                alternative(self.model, raw, label, range(13))
        for ids in ([True], [1.], [-1], [13], [0, 0], [[0]], None, "1"):
            with self.subTest(ids=ids), self.assertRaises(ValueError):
                alternative(self.model, raw, 1, ids)
        valid = alternative(self.model, raw, np.int32(1), np.arange(13, dtype=np.int32))
        self.assertEqual(valid["prediction"], 1)

    def test_full_space_extrapolation_has_nearest_witness(self):
        witness = self.x[130]
        self.assertGreater(self.model.scores(witness)[2] - max(self.model.scores(witness)[:2]), MARGIN)
        for magnitude in (1e3, 1e5, 1e6):
            with self.subTest(magnitude=magnitude):
                raw = self.x[25].copy()
                raw[FEATURES.index("flavanoids")] = magnitude
                a = alternative(self.model, raw, 3, range(13))
                self.assertEqual(a["status"], "verified")
                candidate = raw_input(a["candidate"])
                self.assertEqual(self.model.predict(candidate), 3)
                self.assertGreaterEqual(self.model.scores(candidate)[2] - max(self.model.scores(candidate)[:2]),
                                        MARGIN - TOL)
                A = self.model.weights[2] - self.model.weights[:2]
                scores = self.model.scores(raw)
                b = scores[:2] - scores[2] + MARGIN
                displacement = (candidate - raw) / self.model.scale
                np.testing.assert_array_less(b - A @ displacement, np.full(2, 1e-9))
                optimal = reference(A, b)
                self.assertAlmostEqual(np.linalg.norm(displacement) / optimal, 1., places=10)
                self.assertLessEqual(a["distance"], np.linalg.norm((witness - raw) / self.model.scale))

    def test_cli_rejects_json_boolean_without_writing_report(self):
        with tempfile.TemporaryDirectory(dir=".") as folder:
            root = Path(folder)
            model_path = root / "model.json"
            sample_path = root / "sample.json"
            report_path = root / "report.json"
            good = dict(zip(FEATURES, self.x[25]))
            for state, sample in [(self.state, dict(good, ash=True)),
                                  (dict(self.state, classes=[True, 2, 3]), good)]:
                model_path.write_text(json.dumps(state))
                sample_path.write_text(json.dumps(sample))
                cmd = [sys.executable, "cellar.py", "audit", "--model", str(model_path),
                       "--sample", str(sample_path), "--out", str(report_path)]
                attempt = subprocess.run(cmd, text=True, capture_output=True)
                self.assertEqual(attempt.returncode, 2)
                self.assertIn("错误", attempt.stderr)
                self.assertFalse(report_path.exists())

    def test_precision_failure_never_reported_as_empty(self):
        raw = self.x[25].copy()
        raw[6] = 1e16
        try:
            result = alternative(self.model, raw, 3, range(13))
        except ArithmeticError:
            return
        self.assertEqual(result["status"], "verified")
        self.assertGreaterEqual(result["target_lead"], MARGIN - TOL)
