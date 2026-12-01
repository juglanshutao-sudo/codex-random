import contextlib
import io
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from score import compile_score, grid, load, validate


class ScoreTest(unittest.TestCase):
    def setUp(self):
        self.s = load(ROOT/"examples/slipway.json")

    def display(self, start, count):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            grid(self.s, compile_score(self.s), start, count)
        return [line.split("  ")[-1] for line in out.getvalue().splitlines() if line.startswith("Keel")]

    def test_offset_page_preserves_absolute_beats(self):
        self.assertEqual(self.display(1, 11), ["... x... x..."])

    def test_second_page_preserves_absolute_beats(self):
        self.s["division"] = 5
        second_page = self.display(0, 44)[1]
        self.assertEqual([len(g) for g in second_page.split()], [3, 5, 4])
        self.assertEqual(second_page, "x.. .x... x...")

    def test_untrimmed_and_overlong_names(self):
        for value in (" Keel", "Keel" + " "*1024, "X"*65):
            with self.subTest(value=value):
                self.s["voices"][0]["name"] = value
                with self.assertRaises(ValueError):
                    validate(self.s)
