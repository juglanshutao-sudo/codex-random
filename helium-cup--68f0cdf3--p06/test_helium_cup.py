import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from helium_cup import reduce_run

ROOT = Path(__file__).resolve().parent


def fixture(name):
    return json.loads((ROOT / "examples" / (name + ".json")).read_text())


class ReductionTests(unittest.TestCase):
    def test_published_measurement(self):
        r = reduce_run(fixture("published"))
        self.assertAlmostEqual(r["sample"]["skeletal_volume_cm3"]["mean"], .909, delta=.0005)
        self.assertAlmostEqual(r["sample"]["cycle_density_g_cm3"]["mean"], 2.688, delta=.0005)
        self.assertAlmostEqual(r["check"]["observed_cm3"]["mean"], .628, delta=.0005)
        self.assertIsNone(r["sample"]["skeletal_volume_cm3"]["sd"])

    def test_repeats_and_distinct_density_estimators(self):
        r = reduce_run(fixture("repeats"))
        self.assertEqual(r["calibration"]["empty_sample_cell_cm3"], 20)
        self.assertEqual(r["calibration"]["reference_cm3"], 10)
        samples = [x for x in r["cycles"] if x["kind"] == "sample"]
        for row, expected in zip(samples, [9.9, 10., 10.1], strict=True):
            self.assertAlmostEqual(row["displaced_cm3"], expected)
        self.assertAlmostEqual(r["sample"]["skeletal_volume_cm3"]["sd"], .1)
        self.assertAlmostEqual(r["sample"]["skeletal_volume_cm3"]["rsd_percent"], 1.)
        mean = r["sample"]["mass_over_mean_volume_g_cm3"]
        self.assertAlmostEqual(mean, 2)
        self.assertGreater(r["sample"]["cycle_density_g_cm3"]["mean"], mean)

    def test_invariance_under_common_transducer_unit_and_zero_changes(self):
        d = fixture("published")
        orig = reduce_run(d)
        for row in d["cycles"]:
            for field in ("base", "high", "equilibrium"):
                row[field] = row[field] * 3 + 251
        self.assertEqual(orig["sample"], reduce_run(d)["sample"])

    def test_against_forward_gas_balance(self):
        for direction in ("reference", "sample"):
            case = fixture("repeats")
            case["fill_first"] = direction
            for row in case["cycles"]:
                solid = {"blank": 0, "standard": 5, "sample": 7}[row["kind"]]
                free, ref = 19.2 - solid, 13.8
                fill, other = (free, ref) if direction == "sample" else (ref, free)
                row["equilibrium"] = (row["high"] * fill + row["base"] * other) / (fill + other)
            result = reduce_run(case)
            self.assertAlmostEqual(result["sample"]["skeletal_volume_cm3"]["mean"], 7)

    def test_invalid_data(self):
        for change in [("mass_g", True), ("mass_g", 0), ("fill_first", "both"),
                       ("standard_cm3", math.nan), ("cycles", []), ("check_cm3", 6)]:
            with self.subTest(change=change):
                d = fixture("repeats")
                d[change[0]] = change[1]
                with self.assertRaises(ValueError):
                    reduce_run(d)
        for change in [{"base": 130}, {"id": "s-2"}, {"kind": "unknown"},
                       {"base": "100"}, {"high": math.inf}, {"hi": 130}]:
            d = fixture("repeats")
            d["cycles"][0].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                reduce_run(d)

    def test_bad_volume_and_indistinguishable_standard(self):
        d = fixture("repeats")
        d["cycles"][4].update(base=100, high=130, equilibrium=121)
        for case in [d, fixture("ambiguous")]:
            with self.assertRaises(ValueError):
                reduce_run(case)

    def test_cli_atomic_reopen_and_errors(self):
        def run(*args):
            return subprocess.run([sys.executable, str(ROOT / "helium_cup.py"), *args],
                                  capture_output=True, text=True)
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "audit.json"
            good = ROOT / "examples/published.json"
            args = [str(good), "-o", str(output)]
            self.assertEqual(run(*args).returncode, 0)
            raw = output.read_bytes()
            self.assertEqual(json.loads(raw)["mass_g"], 2.444)
            self.assertEqual(run(*args).returncode, 2)
            self.assertEqual(output.read_bytes(), raw)
            output.unlink()
            for inp in [ROOT / "examples/ambiguous.json", Path(tmp) / "missing.json"]:
                attempt = run(str(inp), "-o", str(output))
                self.assertEqual(attempt.returncode, 2)
                self.assertFalse(output.exists())
            bad = Path(tmp) / "bad.json"
            bad.write_text('{"x":1,"x":2}')
            self.assertIn("重复 JSON 字段", run(str(bad)).stderr)


if __name__ == "__main__":
    unittest.main()
