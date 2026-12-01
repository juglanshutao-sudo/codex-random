import csv
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from bandwidth import study_grid, crossing
from verify import check_base, check_study


class BandwidthTests(unittest.TestCase):
    def test_grid_ids_and_nyquists(self):
        grid = study_grid(48000, 44100)
        self.assertEqual(grid[23485], "v1")
        self.assertEqual(grid[round(.97*22050/5)*5], "extended")
        self.assertTrue(all(0 < f < 24000 and f != 22050 for f in grid))
        self.assertEqual(len([f for f in grid if grid[f]=="v1"]), 8)

    def test_crossing_and_censored(self):
        domain = [(10,0.), (20,-1.), (30,-5.)]
        edge = crossing(domain, lambda f: -(f-17.5)*.4)
        self.assertLessEqual(edge[1]-edge[0], 1)
        self.assertLessEqual(edge[0],25.)
        self.assertGreaterEqual(edge[1],25.)
        self.assertEqual(crossing(domain[:2], lambda f: 0), (20,None))

    def test_stored_results_detect_tampering(self):
        root = Path(__file__).parent/"results"
        with (root/"measurements.csv").open() as f:
            rows = list(csv.DictReader(f))
        summary = json.loads((root/"verdict.json").read_text())
        summary["smallest_stop_advantage_db"] = 22
        with self.assertRaisesRegex(ValueError,"recomputed"):
            check_base(rows,summary)
        if not (root/"bandwidth.csv").is_file():
            self.skipTest("bandwidth results not generated yet")
        with tempfile.TemporaryDirectory() as work:
            directory = Path(work)
            for name in ("bandwidth.csv","bandwidth-summary.csv"):
                shutil.copy(root/name,directory/name)
            path=directory/"bandwidth-summary.csv"
            with path.open() as f:
                rows=list(csv.DictReader(f))
            rows[0]["max_stop_rms_db"]="-999"
            with path.open("w",newline="") as f:
                writer=csv.DictWriter(f,fieldnames=rows[0]); writer.writeheader(); writer.writerows(rows)
            with self.assertRaisesRegex(ValueError,"recomputed"):
                check_study(directory)
