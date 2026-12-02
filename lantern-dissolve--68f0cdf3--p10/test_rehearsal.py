import contextlib
import csv
import io
import json
from pathlib import Path
import tempfile
import unittest

from lantern import main
from rehearsal import FIELDS, audit, worksheet
from render import write_csv
from score import ScoreError, compile_show, read_show

DEMO = Path(__file__).resolve().parent/"demo"


class RehearsalTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.file = Path(self.temp.name)/"takes.csv"
        self.show = read_show(DEMO/"show.json")
        self.perf = compile_show(self.show, DEMO)
        self.rows = list(worksheet(self.show, self.perf))
        for row, window in zip(self.rows, self.perf.windows):
            row.update(observed_start_ms=window["start_ms"], observed_ready_ms=window["ready_ms"])

    def review(self):
        write_csv(self.file, self.rows, FIELDS)
        return audit(self.show, self.perf, self.file)

    def test_full_window_and_reordered_input(self):
        self.rows[0].update(observed_start_ms=3700, observed_ready_ms=5550)
        # Faster mechanism meets the deadline even after the nominal last start.
        self.rows[1].update(observed_start_ms=7251, observed_ready_ms=8600)
        self.rows.reverse()
        result = self.review()
        self.assertEqual(result["conflicting_moves"], 0)
        self.assertEqual(result["minimum_ready_margin_ms"], 0)
        a, b = result["moves"][:2]
        self.assertEqual([a["to"], b["to"]], ["A02", "B02"])
        self.assertEqual(b["travel_over_plan_ms"], -1)

    def test_both_boundaries_checked(self):
        self.rows[0].update(observed_start_ms=3699, observed_ready_ms=5551)
        result = self.review()
        self.assertEqual(result["moves"][0]["issues"], ["before_dark", "late_ready"])
        self.assertEqual(result["conflicting_moves"], 1)
        self.assertEqual(result["minimum_ready_margin_ms"], -1)

    def test_reject_missing_duplicate_stale_and_invalid_observations(self):
        original = self.rows
        changes = [original[1:], [original[0]]+original,
                   [dict(original[0], score_sha256="old")]+original[1:],
                   [dict(original[0], light_ms=5551)]+original[1:],
                   [dict(original[0], observed_start_ms="")]+original[1:],
                   [dict(original[0], observed_ready_ms=3700)]+original[1:]]
        for rows in changes:
            with self.subTest(rows=rows):
                self.rows = rows
                with self.assertRaises(ScoreError):
                    self.review()

    def test_rehearse_cli_and_one_scene(self):
        self.rows[0]["observed_ready_ms"] = 5551
        self.review()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(main(["rehearse", str(DEMO/"show.json"), str(self.file), "--json"]), 1)
        self.assertEqual(json.loads(out.getvalue())["moves"][0]["ready_margin_ms"], -1)
        self.show["slides"] = self.show["slides"][:1]
        self.perf = compile_show(self.show, DEMO)
        self.rows = []
        result = self.review()
        self.assertEqual(result["moves"], [])
        self.assertIsNone(result["minimum_ready_margin_ms"])


if __name__ == "__main__":
    unittest.main()
