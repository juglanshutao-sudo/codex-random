import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def run(design, stock, *args):
    return subprocess.run([sys.executable, ROOT / "ladder_fit.py", design, stock,
                           "--json", *args], capture_output=True, text=True)


class Bench(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.temp = Path(work.name)

    def cases(self, design, stock):
        spec = self.temp / "spec.json"
        spec.write_text(json.dumps(design))
        inventory = self.temp / "stock.csv"
        inventory.write_text("sku,ohm,tol_pct,qty\n" + stock)
        return spec, inventory

    def test_inclusive_boundary_and_quantity(self):
        files = self.cases(dict(vin_v=5, load_ohm=None, target_v=2.5,
                                max_error_v=0, max_source_ma=2.5),
                           "single,1000,0,1\ndouble,1000,0,2\nempty,1000,0,0\n")
        r = run(*files)
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(r.stdout)
        self.assertEqual(data["counts"]["assembled"], 3)
        self.assertEqual([(p["top"], p["bottom"]) for p in data["pairs"]],
                         [("double","double"), ("double","single"), ("single","double")])

    def test_drawer_and_tight_budget(self):
        stock = ROOT / "examples/drawer.csv"
        r = run(ROOT / "examples/bench.json", stock, "--limit", "1")
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(r.stdout)
        self.assertEqual(len(data["pairs"]), 1)
        self.assertEqual((data["pairs"][0]["top"], data["pairs"][0]["bottom"]),
                         ("P18K", "P12K"))
        pair = data["pairs"][0]
        self.assertEqual(pair["power_rating_check"], "unspecified")
        self.assertAlmostEqual(pair["nominal_power"]["top_mw"],
                               (5 - pair["nom_v"]) * pair["nom_source_ma"])
        self.assertAlmostEqual(pair["nominal_power"]["bottom_mw"],
                               pair["nom_v"] * pair["nom_bottom_ma"])
        r = run(ROOT / "examples/tight-budget.json", stock)
        self.assertEqual(r.returncode, 1)
        data = json.loads(r.stdout)
        self.assertFalse(data["pairs"])
        self.assertGreater(data["diagnostics"]["lowest_current_within_voltage"]["over_budget_ma"], 0)

    def test_meter_example(self):
        r = run(ROOT / "examples/meter.json", ROOT / "examples/meter.csv")
        self.assertEqual(r.returncode, 0, r.stderr)
        p = json.loads(r.stdout)["pairs"][0]
        self.assertAlmostEqual(p["open_nom_v"], 0.83893536, places=6)
        self.assertAlmostEqual(p["nom_v"], 0.55914346, places=3)
        self.assertAlmostEqual(p["nom_source_ma"], p["nom_bottom_ma"]+p["nom_load_ma"])

    def test_invalid_duplicated_lot(self):
        files = self.cases(dict(vin_v=5, load_ohm=None, target_v=2.5,
                                max_error_v=0, max_source_ma=0),
                           "x,1000,1,1\nx,1000,1,1\n")
        r = run(*files)
        self.assertEqual(r.returncode, 2)
        self.assertIn("duplicate", r.stderr)
        self.assertNotIn("Traceback", r.stderr)
