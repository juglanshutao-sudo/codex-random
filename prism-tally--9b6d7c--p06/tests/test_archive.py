import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
from archive import reopen
from inventory import InputError, estimate


class ArchiveTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "received.json"
        self.card = estimate(BASE / "examples/points.csv", BASE / "examples/trees.csv", "half")

    def open_card(self, data):
        self.path.write_text(json.dumps(data), encoding="utf8")
        return reopen(self.path)

    def test_v1_archive_remains_readable(self):
        self.assertEqual(reopen(BASE / "evidence/field.json")["format"], "prism-tally/1")
        self.assertEqual(reopen(BASE / "evidence/clemson.json")["stand"]["ba_ft2_ac"], 50)

    def test_v2_original_baf_precision_survives_reopen(self):
        points = self.path.parent / "points.csv"
        trees = self.path.parent / "trees.csv"
        points.write_text("point,baf_ft2_ac\nA,10000000.000000000001\n")
        # At BAF exactly ten million, 100 in DBH has a 0.275-ft limit.
        trees.write_text("point,tree,species,dbh_in,basis,distance_ft,slope_pct\nA,1,oak,100,horizontal,0.275,\n")
        saved = estimate(points, trees, "half")
        points.unlink()
        trees.unlink()
        recovered = self.open_card(saved)
        self.assertEqual(recovered["trees"][0]["decision"], "out")
        self.assertEqual(recovered["points"][0]["baf_input"], "10000000.000000000001")

    def test_derived_fields_checked_at_all_levels(self):
        for group, index, field, value in [
            ("trees", 1, "weight", 1), ("trees", 1, "stand_tpa", 42),
            ("trees", 0, "limit_ft", 27), ("points", 2, "records", True),
            ("species", 0, "ba_ft2_ac", 100), ("stand", None, "tpa", 46),
        ]:
            data = copy.deepcopy(self.card)
            target = data[group] if index is None else data[group][index]
            target[field] = value
            with self.subTest(group=group, field=field), self.assertRaisesRegex(InputError, field):
                self.open_card(data)

    def test_cli_refuses_reviewers_modified_weight_even_if_tracing_another_tree(self):
        self.card["trees"][1]["weight"] = 1
        self.path.write_text(json.dumps(self.card))
        run = subprocess.run([sys.executable, "-B", str(BASE / "tally.py"), "trace",
                              str(self.path), "R02", "03"], capture_output=True, text=True)
        self.assertEqual(run.returncode, 2)
        self.assertIn("report.trees[1].weight: stored 1, calculated 0.5", run.stderr)
        self.assertEqual(run.stdout, "")
