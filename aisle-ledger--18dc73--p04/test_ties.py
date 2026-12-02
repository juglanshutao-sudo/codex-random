import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from experiment import case


class TieOrderTest(unittest.TestCase):
    def test_coordinate_mode_is_invariant_to_order_and_maps_source_indices(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder, "order.json")
            obj = case("middle", 219, 8)
            reports = []
            for _ in range(2):
                file.write_text(json.dumps(obj))
                cmd = [sys.executable, "aisle.py", str(file), "--method", "two-opt", "--tie-order", "coordinate"]
                doc = json.loads(subprocess.check_output(cmd))
                positions = [obj["depot"], *obj["picks"]]
                self.assertEqual(doc["points"], [positions[i] for i in doc["input_point_indices"]])
                reports.append(doc["routes"])
                obj["picks"].reverse()
            self.assertEqual(reports[0], reports[1])
