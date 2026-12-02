import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SVG = "{http://www.w3.org/2000/svg}"


class ShopTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.directory = Path(self.tmp.name)

    def run_cli(self, *args, success=True):
        process = subprocess.run([sys.executable, ROOT / "folio.py", *args], cwd=self.directory,
                                 capture_output=True, text=True)
        if success:
            self.assertEqual(process.returncode, 0, process.stderr)
        else:
            self.assertNotEqual(process.returncode, 0)
            self.assertNotIn("Traceback", process.stderr)
        return process

    def init(self, *options):
        self.run_cli("new", "record.json", "--stock", "3", "--kerf", ".16", "--step", ".04",
                     "--material", "birch", "--machine", "bed 2", "--source", "test fixture", *options)

    def data(self):
        return json.loads((self.directory / "record.json").read_text())

    def test_sweep_and_reread(self):
        self.init()
        self.run_cli("coupon", "record.json", "comb.svg")
        report = json.loads(self.run_cli("check", "record.json", "comb.svg").stdout)
        self.assertEqual(report["slot_paths_mm"], [2.72, 2.76, 2.8, 2.84, 2.88, 2.92, 2.96])
        self.assertEqual(report["closed_contours"], 1)
        self.assertGreater(report["minimum_web_mm"], 2)

    def test_choose_caliper_measurement_and_pair(self):
        self.init()
        self.run_cli("log", "record.json", "4", "snug", "--opening", "3.00", "--source", "caliper C")
        self.run_cli("select", "record.json", "1")
        self.run_cli("pair", "record.json", "joint.svg", "--width", "3")
        report = json.loads(self.run_cli("check", "record.json", "joint.svg").stdout)
        self.assertEqual(report["slot_paths_mm"], [2.84])
        self.assertEqual(report["tab_path_mm"], 3.16)
        self.assertEqual(report["finished_clearance_mm"], 0)
        self.assertEqual(self.data()["selection"]["kerf_source"], "measured opening, observation 1")

    def test_empirical_clearance_carries_to_new_width(self):
        self.init()
        self.run_cli("log", "record.json", "3", "snug", "--source", "hand fit")
        self.run_cli("select", "record.json", "1")
        self.run_cli("pair", "record.json", "joint.svg", "--width", "10")
        report = json.loads(self.run_cli("check", "record.json", "joint.svg").stdout)
        self.assertEqual(report["slot_paths_mm"], [9.8])
        self.assertEqual(report["tab_path_mm"], 10.16)
        self.assertEqual(report["finished_clearance_mm"], -.04)
        self.assertIn("initial", self.data()["selection"]["kerf_source"])

    def test_inches_and_observation_units(self):
        self.run_cli("new", "record.json", "--unit", "in", "--stock", ".125", "--kerf", ".006",
                     "--step", ".002", "--machine", "A", "--material", "B", "--source", "test")
        self.run_cli("log", "record.json", "4", "slip", "--opening", ".126", "--source", "gauge")
        self.run_cli("select", "record.json", "1")
        self.run_cli("pair", "record.json", "pair.svg", "--width", ".5")
        report = json.loads(self.run_cli("check", "record.json", "pair.svg").stdout)
        self.assertAlmostEqual(report["tab_path_mm"], 12.8778)
        self.assertAlmostEqual(report["finished_clearance_mm"], .0254)

    def test_reject_bad_record_and_overwrites(self):
        self.init()
        orig = (self.directory / "record.json").read_bytes()
        self.run_cli("log", "record.json", "8", "snug", "--source", "x", success=False)
        self.run_cli("select", "record.json", "1", success=False)
        self.run_cli("pair", "record.json", "x.svg", success=False)
        self.run_cli("coupon", "record.json", "record.json", success=False)
        self.run_cli("log", "record.json", "4", "snug", "--opening", "nan", "--source", "x", success=False)
        self.assertEqual((self.directory / "record.json").read_bytes(), orig)

    def test_submicron_center_coordinate_round_trip(self):
        self.init("--stock", "3.123457")
        self.run_cli("coupon", "record.json", "comb.svg")
        report = json.loads(self.run_cli("check", "record.json", "comb.svg").stdout)
        self.assertEqual(report["slot_paths_mm"][3], 2.963457)

    def test_tampered_sheet(self):
        self.init()
        self.run_cli("coupon", "record.json", "comb.svg")
        path = self.directory / "comb.svg"
        tree = ET.parse(path)
        tree.getroot().set("width", "10in")
        tree.write(path)
        self.run_cli("check", "record.json", "comb.svg", success=False)


if __name__ == "__main__":
    unittest.main()
