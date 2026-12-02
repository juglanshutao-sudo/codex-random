import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from curve_budget import Series


class SignalRange(unittest.TestCase):
    def test_unit_residual_next_to_outlier_survives_cli(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "outlier.csv"
            path.write_text("x,y\n0,-1e30\n1,1\n2,2\n3,1\n")
            raw = subprocess.check_output([sys.executable, "curve_budget.py", str(path),
                                           "--budget", "3", "--method", "lttb"])
        record = json.loads(raw)
        self.assertEqual(record["indices"], [0, 1, 3])
        self.assertEqual(record["rmse"], 0.5)

    def test_large_residual_norm(self):
        series = Series([0,1,2], [0,1e300,0])
        self.assertAlmostEqual(series.scores([0,2])["rmse"] / 1e300, 1 / math.sqrt(3))

    def test_residual_between_opposite_large_endpoints(self):
        series = Series([0, 1, 2], [-1e30, 1, 1e30])
        self.assertAlmostEqual(series.scores([0, 2])["rmse"], 1 / math.sqrt(3))
