from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from calibration import Design, LEVELS, publish_results
from sensitivity import geometry


class Outputs(unittest.TestCase):
    def test_conflict_keeps_old_contents(self):
        with TemporaryDirectory() as folder:
            target = Path(folder)
            (target / "trials.csv").write_text("previous result")
            (target / "summary.json").mkdir()
            with self.assertRaisesRegex(ValueError, "fresh directory"):
                publish_results(target, [{"a": 1}], {"ok": True})
            self.assertEqual((target / "trials.csv").read_text(), "previous result")
            self.assertTrue((target / "summary.json").is_dir())

    def test_republish_and_wrong_snapshot(self):
        with TemporaryDirectory() as folder:
            target = Path(folder) / "fresh"
            for _ in range(2):
                publish_results(target, [{"a": 1}], {"ok": True})
            with self.assertRaises(ValueError):
                publish_results(target, [{"a": 2}], {"ok": True})
            self.assertEqual((target / "trials.csv").read_bytes(), b"a\n1\n")


class Geometry(unittest.TestCase):
    def test_matched_coordinates_noise_and_shift(self):
        for seed in range(100):
            d = Design.generate(seed)
            for k in LEVELS:
                original = d.sample("bad", k)
                self.assertEqual(geometry(d, k, "one_sided"), original)
                fixed = geometry(d, k, "two_sided_fixed_shift")
                coherent = geometry(d, k, "two_sided_wrong_line")
                self.assertEqual(sum(p.x <= -8 for p in fixed), k // 2)
                self.assertEqual(sum(p.x >= 8 for p in fixed), k // 2)
                for i, (a, b, c) in enumerate(zip(original, fixed, coherent)):
                    self.assertEqual(b.x, c.x)
                    self.assertEqual(abs(a.x), abs(b.x))
                    self.assertEqual(a.moved_or_shifted, b.moved_or_shifted)
                    self.assertAlmostEqual(a.y - 1.5 * a.x, b.y - 1.5 * b.x, places=11)
                    if c.moved_or_shifted:
                        self.assertAlmostEqual(c.y - (0.5 - 2.5 * c.x), d.noise[i], places=11)
                    else:
                        self.assertEqual(a, c)
