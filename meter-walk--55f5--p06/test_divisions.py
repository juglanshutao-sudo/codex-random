"""Regression corpus for score-order divisions. Expected results use absolute q."""
import itertools
import json
from pathlib import Path
import tempfile
import unittest

import meterwalk as mw
from test_meterwalk import run

FIXTURES = Path(__file__).parent / "fixtures"


class DivisionTests(unittest.TestCase):
    def test_rewind_both_ways_chord_anchor_and_inheritance(self):
        first, second = mw.audit(mw.load_score(FIXTURES / "divisions.musicxml"))
        self.assertEqual(first["division_map"], [
            {"q": "0", "divisions": "2"}, {"q": "1", "divisions": "6"}, {"q": "3/2", "divisions": "4"}])
        events = first["events"]
        self.assertEqual([e["divisions"] for e in events], list("2644622264462"))
        self.assertEqual([e["cursor_after"] for e in events],
                         ["1","3/2","3","3/2","1","0","1","1","3/2","3","3/2","1","0"])
        self.assertEqual((events[7]["start"], events[7]["end"]), ("0","1"))
        self.assertEqual([first["extent"], first["final_cursor"], second["extent"]], ["3","0","3"])
        self.assertEqual(second["division_map"], [{"q": "0", "divisions": "4"}])
        self.assertFalse(first["findings"] or second["findings"])

    def test_late_declaration_applies_to_first_voice(self):
        result = run(FIXTURES / "divisions-late.musicxml", "--json","--timeline")
        self.assertEqual(result.returncode, 0, result.stderr)
        row, = json.loads(result.stdout)["measures"]
        self.assertEqual([e["cursor_after"] for e in row["events"]], ["1","2","1","2"])
        self.assertEqual(row["events"][1]["divisions"], "6")
        self.assertEqual(row["voices"]["lower"]["gaps"], [["0","1"]])

    def test_crossing_is_rejected_with_source_location(self):
        score = (FIXTURES / "divisions.musicxml").read_text()
        cases = [
            ("<backup><duration>6", "<backup><duration>7", "backup at child 7 from 3q"),
            ("<forward><duration>3", "<forward><duration>4", "forward at child 12 from 1q"),
        ]
        for old, new, location in cases:
            with self.subTest(location=location), tempfile.TemporaryDirectory() as d:
                file = Path(d) / "cross.musicxml"
                file.write_text(score.replace(old, new, 1))
                result = run(file, "--json")
                self.assertEqual(result.returncode, 2)
                self.assertFalse(result.stdout)
                self.assertIn("P1 measure 1", result.stderr)
                self.assertIn(location, result.stderr)
                self.assertIn("crosses divisions change at 3/2q", result.stderr)

    def test_note_can_span_change(self):
        score = (FIXTURES / "divisions.musicxml").read_text()
        head = score.split("<note><pitch><step>F")[0]
        tail = '<note><rest/><duration>6</duration><voice>2</voice></note></measure></part></score-partwise>'
        row, = mw.audit(mw.xml((head + tail).encode()))
        self.assertEqual(row["events"][-1]["end"], "3")
        self.assertEqual(row["events"][-1]["divisions"], "2")
        self.assertEqual(row["findings"], [])

    def test_change_after_a_sustained_note_is_placed_on_score_clock(self):
        score = (FIXTURES / "divisions.musicxml").read_text()
        head = score.split("<note><pitch><step>F")[0]
        tail = ('<note><rest/><duration>6</duration><voice>2</voice></note>'
                '<attributes><divisions>8</divisions></attributes>'
                '</measure></part></score-partwise>')
        row, = mw.audit(mw.xml((head + tail).encode()))
        self.assertEqual(row["division_map"][-1], {"q":"3", "divisions":"8"})
        self.assertEqual(row["findings"], [])

    def test_permuted_segment_scales(self):
        # All source voices cover three fixed intervals of 1q. Re-encode their
        # local counts under distinct scales, including fractional divisions.
        for rates in itertools.permutations(["1","2","2.5","7","12"], 3):
            with self.subTest(rates=rates):
                first = ""
                second = ""
                back = ""
                for scale in rates:
                    first += f"<attributes><divisions>{scale}</divisions></attributes>"
                    first += f"<note><rest/><duration>{scale}</duration><voice>1</voice></note>"
                    second += f"<note><rest/><duration>{scale}</duration><voice>2</voice></note>"
                    back = f"<backup><duration>{scale}</duration></backup>" + back
                score = f'<score-partwise><part id="P"><measure number="1">{first}{back}{second}</measure></part></score-partwise>'
                row, = mw.audit(mw.xml(score.encode()))
                self.assertEqual([e["cursor_after"] for e in row["events"]], list("123210123"))
                self.assertEqual(row["voices"], {"1":{"gaps":[],"occupied":"3"}, "2":{"gaps":[],"occupied":"3"}})


if __name__ == "__main__":
    unittest.main()
