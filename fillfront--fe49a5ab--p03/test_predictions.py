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

    def test_wrong_clique_order_keeps_every_later_observation(self):
        data = io.StringIO()
        # A valid natural permutation of this chordal graph adds six edges.
        with patch.object(experiment, "CASES", {"chain": (2,)}), \
             patch.object(experiment, "LABELS", ["canonical"]), \
             patch.object(experiment, "chain_witness", lambda blocks: range(5*blocks-1)):
            experiment.run_study(data)
        rows = list(csv.DictReader(io.StringIO(data.getvalue()), delimiter="\t"))
        witness = next(row for row in rows if row["method"] == "clique_witness")
        self.assertEqual((witness["prediction"], witness["fill"], witness["peak"]), ("refuted", "6", "5"))
        self.assertEqual(rows[-1]["method"], "opt_peak")
