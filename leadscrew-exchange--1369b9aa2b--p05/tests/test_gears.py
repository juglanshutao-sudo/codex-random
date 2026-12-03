import csv
from fractions import Fraction as F
from itertools import permutations
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import gears


class GearTests(unittest.TestCase):
    def setUp(self):
        self.job = gears.read(ROOT / "examples/grizzly-13.json")

    def test_manufacturer_table(self):
        order = gears.build(self.job, "all", 20, 1)
        row = next(r for r in order["rows"] if r["gears"] == [40, 65, 60, 30])
        self.assertEqual((row["ratio"], row["tpi"], row["error_ppm"]), ("16/13", "13", "0"))

    def test_exact_conversion(self):
        data = gears.read(ROOT / "examples/metric-translation.json")
        self.assertEqual(gears.build(data, "all", 2, 1)["rows"][0]["pitch_mm"], "1")

    def test_physical_stock_oracle(self):
        for physical in ([20], [20, 20], [20, 20, 20, 20], [20, 20, 40, 60], [21, 30, 37, 42, 61]):
            with self.subTest(physical=physical):
                stock = {n: physical.count(n) for n in set(physical)}
                expected = {}
                for size in (2, 4):
                    for arr in permutations(physical, size):
                        meshes = sorted(zip(arr[::2], arr[1::2]))
                        key = sum((tuple(pair) for pair in meshes), ())
                        ratio = F(arr[0], arr[1])
                        if size == 4:
                            ratio *= F(arr[2], arr[3])
                        expected[key] = ratio
                actual = list(gears.candidates(stock, "all"))
                self.assertEqual(len(actual), len(dict(actual)))
                self.assertEqual(dict(actual), expected)

    def test_all_mounting_orders(self):
        order = gears.build(self.job, "compound", 50, 1)
        actual = {tuple(layout) for row in order["rows"] for layout in row["layouts"]}
        self.assertEqual(actual, set(permutations([40, 65, 60, 30])))
        equal = dict(self.job, gears=[{"teeth": 40, "count": 4}])
        self.assertEqual(gears.build(equal, "compound", 4, 1)["rows"][0]["layouts"],
                         [[40, 40, 40, 40]])

    def test_saved_order_versions(self):
        legacy = gears.verify(ROOT / "examples/grizzly-order.json")
        self.assertEqual(legacy["format"], gears.LEGACY)
        self.assertEqual(legacy["rows"][legacy["selected"] - 1]["gears"], [40, 65, 60, 30])
        with tempfile.TemporaryDirectory() as directory:
            dest = Path(directory) / "job.json"
            chosen = gears.build(self.job, "all", 8, 2, 2)
            dest.write_text(json.dumps(chosen))
            checked = gears.verify(dest)
            selected = next(r for r in csv.DictReader(gears.export(checked).splitlines())
                            if r["selected"] == "1")
            self.assertEqual([selected[k] for k in ("driver1","driven1","driver2","driven2")],
                             ["60", "30", "40", "65"])
            with self.assertRaisesRegex(ValueError, "安装次序"):
                gears.build(self.job, "simple", 8, 1, 2)
            chosen["rows"][1]["layouts"].reverse()
            dest.write_text(json.dumps(chosen))
            with self.assertRaisesRegex(ValueError, "重新计算"):
                gears.verify(dest)

    def test_shaft_windows_independent_permutations(self):
        data = gears.read(ROOT / "examples/shaft-window.json")
        expected = set()
        for a,b,c,d in permutations((30, 40, 60, 65)):
            if a == 60 and a + b == 90 and c + d == 105:
                expected.add((a,b,c,d))
        order = gears.build(data, "compound", 100, 1)
        actual = {tuple(layout) for row in order["rows"] for layout in row["layouts"]}
        self.assertEqual(actual, expected)
        self.assertEqual(order["rows"][0]["gears"], [60, 30, 40, 65])
        self.assertEqual(gears.build(data, "compound", 1, 1)["rows"][0]["tpi"], "13")
        data["machine"]["centers_mm"]["AB"] = ["45.001", "45.01"]
        with self.assertRaisesRegex(ValueError, "没有方案"):
            gears.build(data, "compound", 100, 1)

    def test_direct_mesh_applies_only_AD(self):
        data = gears.read(ROOT / "examples/metric-translation.json")
        data["machine"] = {"module_mm": "1/2", "slots": {"A": [40], "D": [127], "B": [999]},
                           "centers_mm": {"AD": ["41.75", "41.75"], "CD": [1, 1]}}
        result = gears.build(data, "simple", 1, 1)
        self.assertEqual(result["rows"][0]["pitch_mm"], "1")
        data["machine"]["slots"]["D"] = [40]
        with self.assertRaisesRegex(ValueError, "没有方案"):
            gears.build(data, "simple", 1, 1)

    def test_bad_machine_and_legacy_export(self):
        for machine in ({}, {"slots":{}}, {"slots":{"A":[]}}, {"module_mm":"1"},
                        {"centers_mm":{"AD":[1,2]}}, {"slots":{"E":[30]}},
                        {"module_mm":1,"centers_mm":{"AB":[2,1]}}, {"slots":{"A":[True]}}):
            with self.subTest(machine=machine), self.assertRaises(ValueError):
                gears.build(dict(self.job, machine=machine), "all", 1, 1)
        v1 = gears.verify(ROOT / "examples/grizzly-order.json")
        self.assertEqual(gears.export(v1).encode(), (ROOT / "examples/grizzly-table.csv").read_bytes())
        v2 = gears.verify(ROOT / "examples/reversed-order.json")
        self.assertEqual(gears.export(v2).encode(), (ROOT / "examples/reversed-table.csv").read_bytes())

    def test_relative_error(self):
        order = gears.build(self.job, "simple", 12, 1)
        self.assertTrue(any(F(row["drift_mm"]) < 0 for row in order["rows"]))
        for row in order["rows"]:
            expected = (F(row["pitch_mm"]) - F(127, 65)) * F(254, 5) / F(127, 65)
            self.assertEqual(F(row["drift_mm"]), expected)

    def test_malformed_inputs(self):
        for target in ("0", "-1", "NaN", "1/0", "1e4000"):
            with self.subTest(target=target), self.assertRaises(ValueError):
                gears.build(dict(self.job, length_mm=target), "all", 8, 1)
        with self.assertRaisesRegex(ValueError, "没有方案"):
            gears.build(dict(self.job, gears=[{"teeth": 65, "count": 1}]), "all", 1, 1)

    def test_actual_cli_and_recovery(self):
        def run(*args):
            return subprocess.run([sys.executable, str(ROOT / "gears.py"), *map(str, args)],
                                  capture_output=True, text=True)

        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "order.json"
            table = Path(directory) / "order.csv"
            sample = ROOT / "examples/grizzly-13.json"
            fail = run("plan", sample, "--limit", "0", "--save", out)
            self.assertEqual(fail.returncode, 2)
            self.assertFalse(out.exists())
            generated = run("plan", sample, "--pick", 2, "--save", out)
            self.assertEqual(generated.returncode, 0, generated.stderr)
            self.assertEqual(run("show", out).stdout, generated.stdout)
            self.assertEqual(run("csv", out, table).returncode, 0)
            with table.open() as stream:
                chosen = next(row for row in csv.DictReader(stream) if row["selected"] == "1")
            self.assertEqual((chosen["driver1"], chosen["driven1"], chosen["tpi"]), ("40", "65", "13"))
            edited = json.loads(out.read_text())
            edited["rows"][0]["ratio"] = "1"
            out.write_text(json.dumps(edited))
            self.assertEqual(run("show", out).returncode, 2)
            self.assertEqual(run("csv", out, table).returncode, 2)
            self.assertTrue(table.read_bytes().endswith(b"\r\n"))


if __name__ == "__main__":
    unittest.main()
