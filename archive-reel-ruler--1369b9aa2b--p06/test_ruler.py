import csv
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from decimal import Decimal

from ruler import FIELDS, FRAMES_PER_FOOT, RESULTS, estimate, length_m

ROOT = Path(__file__).resolve().parent


def sample():
    with (ROOT / "examples/bench.csv").open(encoding="utf-8") as f:
        return next(csv.DictReader(f))


def record(row):
    return dict(zip(FIELDS + RESULTS, next(estimate(row))))


class BenchTests(unittest.TestCase):
    def test_industrial_published_example(self):
        self.assertAlmostEqual(float(length_m(400, 76, 23)), 5266, delta=1)

    def test_point_empty_and_overlap(self):
        row = dict(sample(), pack_lo="2", pack_hi="2", core_lo="2", core_hi="2")
        self.assertEqual(record(row)["ft_hi"], "0.0")
        overlap = record(dict(row, pack_hi="2.5"))
        self.assertEqual((overlap["ft_lo"], overlap["condition"]), ("0.0", "可为空卷"))

    def test_metric_matches_inches(self):
        row = sample()
        metric = dict(row, unit="mm")
        for key in ("pack_lo", "pack_hi", "core_lo", "core_hi"):
            metric[key] = str(Decimal(row[key]) * Decimal("25.4"))
        for key in ("m_lo", "m_hi", "sec_lo", "ft_hi"):
            self.assertEqual(record(row)[key], record(metric)[key])

    def test_monotonicity(self):
        row = sample()
        original = record(row)
        for change in [dict(pack_lo="6.1", pack_hi="6.2"),
                       dict(pitch_lo_um="180", pitch_hi_um="190")]:
            smaller = record(dict(row, **change))
            for key in ("ft_lo", "ft_hi"):
                self.assertLess(Decimal(smaller[key]), Decimal(original[key]))

    def test_frame_standards(self):
        self.assertEqual([FRAMES_PER_FOOT[k] for k in ("regular8","super8","16mm","35mm-4perf")],
                         [80,72,40,16])
        self.assertEqual(round(400 * FRAMES_PER_FOOT["16mm"] / 24), 667)

    def test_error_inputs(self):
        for change in [dict(core_lo="9", core_hi="10"), dict(core_lo="0"),
                       dict(gauge="8mm"), dict(unit="cm"), dict(basis=""),
                       dict(fps="24|24.00"), dict(fps="Infinity"), dict(pack_hi="NaN"),
                       dict(gauge="unknown"), dict(pitch_lo_um="200")]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                record(dict(sample(), **change))

    def test_catalog_replay_and_failure_preserves_old_copy(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "catalog.csv"
            base = [sys.executable, str(ROOT / "ruler.py")]
            subprocess.run(base + [str(ROOT / "examples/bench.csv"), "-o", str(out)], check=True)
            original = out.read_bytes()
            self.assertEqual(original, (ROOT / "examples/catalog.csv").read_bytes())
            rows = list(csv.DictReader(io.StringIO(original.decode())))
            self.assertEqual(len(rows), 6)
            self.assertEqual([r["scenario_fps"] for r in rows if r["reel_id"]=="BOX-12"], ["18","24"])
            self.assertEqual(rows[-1]["sec_hi"], "")
            result = subprocess.run(base + [str(ROOT / "examples/error.csv"), "-o", str(out)],
                                    capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn("BAD-1", result.stderr.decode())
            self.assertEqual(out.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
