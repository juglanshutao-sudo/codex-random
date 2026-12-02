"""Optional integration test using Chromium's WebVTT parser and font rendering."""
import importlib.util
import shutil
import unittest
from pathlib import Path

AVAILABLE = bool(importlib.util.find_spec("playwright") and shutil.which("chromium"))


@unittest.skipUnless(AVAILABLE, "requires optional Playwright and Chromium")
class PlayerAuditTest(unittest.TestCase):
    def test_equal_cell_widths_have_distinct_visual_width_and_dialogue_breaks(self):
        from player_audit import audit
        fixture = Path(__file__).parent / "evidence/player-sample.vtt"
        report = audit(fixture, shutil.which("chromium"), "DejaVu Sans", 24, 90)
        self.assertEqual([r["id"] for r in report["cues"]], ["narrow", "wide", "dialog"])
        narrow, wide, dialogue = report["cues"]
        self.assertFalse(narrow["overflow"])
        self.assertTrue(wide["overflow"])
        self.assertEqual(dialogue["lines"], ["-Hello!", "-Hello."])
        self.assertEqual(dialogue["start"], 2)
