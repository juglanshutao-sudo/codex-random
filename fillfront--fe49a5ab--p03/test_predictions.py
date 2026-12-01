import csv
import io
from unittest import TestCase
from unittest.mock import patch
import experiment

class PredictionTests(TestCase):
    def test_refutation_is_emitted_with_later_measurements(self):
        data = io.StringIO()
        def prediction(name, size, labels, method, result):
            return False if method == "natural" else None
        with patch.object(experiment, "CASES", {"tree": (2,)}), \
             patch.object(experiment, "LABELS", ["canonical"]), \
             patch.object(experiment, "check_prediction", prediction):
            experiment.run_study(data)
        rows = list(csv.DictReader(io.StringIO(data.getvalue()), delimiter="\t"))
        self.assertEqual([r["prediction"] for r in rows if r["method"]=="natural"], ["refuted"])
        self.assertTrue(any(r["method"]=="opt_peak" for r in rows))
