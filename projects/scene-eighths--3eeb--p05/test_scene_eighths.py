import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scene_eighths import LayoutError, build, cell_width

ROOT = Path(__file__).parent


class AnatomyTests(unittest.TestCase):
    def test_force_number_and_metadata(self):
        report, _ = build("Title: 河\nAuthor: A\n\n# Act\n\n.外景 河 #1A#\n\n@小舟 (V.O.)\n（水边）\n潮来了。\n\n[[INT. GHOST]]")
        scene, = report["scenes"]
        self.assertEqual(("1A", "外景 河", ["小舟"]), (scene["scene"], scene["heading"], scene["cast"]))
        self.assertEqual(5, scene["rows"])
        self.assertEqual(1, scene["eighths"])

    def test_spanning_break_charges_no_empty_tail(self):
        report, pages = build("EXT. ROAD #A#\n\nwind\n\n===\n\na bell\n\nINT. CABIN #B#\n\nquiet")
        a, b = report["scenes"]
        self.assertEqual((4, 1), (a["rows"], a["eighths"]))
        self.assertEqual([[1, 1, 3], [2, 1, 1]], a["spans"])
        self.assertEqual([[2, 3, 5]], b["spans"])
        self.assertEqual(report["physical_pages"], len(pages))
        self.assertEqual(1, report["unassigned_printed_rows"])

    def test_long_dialogue_continues_with_real_words(self):
        speech = "\n".join(f"speech-{i:02}" for i in range(69))
        report, pages = build("INT. TRAIN\n\nADA\n" + speech)
        self.assertEqual(2, len(pages))
        self.assertIn("(MORE)", [r.text.strip() for r in pages[0]])
        self.assertIn("ADA (CONT'D)", [r.text.strip() for r in pages[1]])
        words = [r.text.strip() for p in pages for r in p if r.kind == "speech"]
        self.assertEqual(speech.splitlines(), words)
        self.assertEqual(74, report["scenes"][0]["rows"])

    def test_concurrent_dialogue_uses_shared_height(self):
        r, pages = build("INT. BUS\n\nADA\nHello.\nLook.\n\nBOB ^\nWait.")
        self.assertEqual(["ADA", "BOB"], r["scenes"][0]["cast"])
        self.assertEqual(5, r["scenes"][0]["rows"])
        self.assertTrue(any("Hello." in x.text and "Wait." in x.text for x in pages[0]))

    def test_error_identifies_duplicate_and_unclosed_note(self):
        with self.assertRaisesRegex(LayoutError, "行 3"):
            build("INT. A #9#\n\nEXT. B #9#")
        with self.assertRaisesRegex(LayoutError, "行 1"):
            build("/* missing")

    def test_width_and_rounding(self):
        self.assertEqual(4, cell_width("中e\u0301文") - 1)
        report, _ = build("INT. TABLE\n\n" + "\n".join("r" for _ in range(6)))
        self.assertEqual((8, 2, "3/28"), tuple(report["scenes"][0][k] for k in ("rows", "eighths", "rounding_over_pages")))

    def test_page_break_inside_contiguous_action(self):
        report, pages = build("INT. HALL #A#\n\nEveryone waits.\n===\nDawn.\n\n.外景 #B#\n\nA bird.")
        self.assertEqual(2, len(pages))
        self.assertEqual("Dawn.", pages[1][0].text)
        self.assertEqual([[1, 1, 3], [2, 1, 1]], report["scenes"][0]["spans"])

    def test_heading_keeps_real_opening_speech(self):
        source = "EXT. PIER #A#\n\n" + "action.\n"*49 + "\nINT. BOAT #B#\n\nMAYA\n(quietly)\n(very quietly)\nA bell rings."
        report, pages = build(source)
        self.assertEqual([[2, 1, 6]], report["scenes"][1]["spans"])
        self.assertEqual("A bell rings.", pages[1][5].text.strip())

    def test_sixty_fourths_and_two_source_lines(self):
        report, pages = build("INT. BOAT\n\nADA\nHi.\n\nBEA ^\nYes.")
        strip = report["scenes"][0]
        self.assertEqual((4, 5, "3/448"), (strip["rows"], strip["nearest_64ths"], strip["quantization_error_pages"]))
        self.assertEqual((4, 7), (pages[0][-1].source, pages[0][-1].right_source))

    def test_cli_roundtrip_and_conflict(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "交接"
            args = [sys.executable, str(ROOT / "scene_eighths.py"), str(ROOT / "examples/tide.fountain"), "--out", str(out)]
            first = subprocess.run(args, capture_output=True)
            self.assertEqual(0, first.returncode, first.stderr)
            data = json.loads((out / "breakdown.json").read_text())
            with (out / "strips.csv").open(newline="") as f:
                strips = list(csv.DictReader(f))
            self.assertEqual(len(strips), len(data["scenes"]))
            self.assertIn("01:01", (out / "pages.txt").read_text())
            second = subprocess.run(args, capture_output=True)
            self.assertEqual(2, second.returncode)
            self.assertEqual(data, json.loads((out / "breakdown.json").read_text()))


if __name__ == "__main__":
    unittest.main()
