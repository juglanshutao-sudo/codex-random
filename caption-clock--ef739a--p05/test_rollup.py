from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

import rollup


HERE = Path(__file__).resolve().parent


def vtt(*frames):
    rows = ["WEBVTT", ""]
    for a, b, text in frames:
        rows += [f"{rollup.stamp(a)} --> {rollup.stamp(b)}", text, ""]
    return "\n".join(rows).encode()


class Restoration(unittest.TestCase):
    def test_different_occurrences_same_text(self):
        report = rollup.reconstruct((HERE / "examples/harbor.vtt").read_bytes())
        self.assertEqual([line["text"] for line in report["lines"]],
                         ["Mei: Radio check.", "Ready now.", "Ready now.",
                          "Raise the green flag.", "Ready now."])
        self.assertEqual([w["line_ids"] for w in report["windows"]],
                         [[1], [1], [1, 2], [2, 3], [3, 4], [5]])
        self.assertEqual(report["cues"][0]["end_ms"], 1600)
        self.assertEqual([o["source_line"] for o in report["lines"][0]["observations"]], [4, 7, 10])

    def test_ambiguous_repeat_preserved(self):
        report = rollup.reconstruct(vtt((0, 900, "Go!"), (900, 1800, "Go!")))
        self.assertEqual(len(report["lines"]), 2)
        self.assertIn("retained", report["windows"][1]["review"])

    def test_reset_with_gap_and_empty(self):
        r = rollup.reconstruct(vtt((0, 500, "A"), (550, 800, "A\nB")))
        self.assertEqual(len(r["lines"]), 3)
        r = rollup.reconstruct(vtt((0, 500, "A"), (550, 800, "A\nB")), gap=50)
        self.assertEqual(len(r["lines"]), 2)
        r = rollup.reconstruct(vtt((0, 500, "A"), (500, 550, " "), (550, 800, "A\nB")))
        self.assertEqual(len(r["lines"]), 3)

    def test_srt_bom_crlf_and_markup(self):
        raw = "\ufeff1\r\n00:00:01,100 --> 00:00:02,400\r\n<b>雪</b> &amp; sand\r\n".encode()
        r = rollup.reconstruct(raw)
        self.assertEqual(r["lines"][0]["text"], "雪 & sand")
        self.assertEqual(r["windows"][0]["cue_id"], "1")

    def test_native_region_and_overlaps_rejected(self):
        inputs = [b"WEBVTT\n\nREGION\nid:field\nscroll:up\n",
                  vtt((0, 1000, "A"), (999, 2000, "A\nB")),
                  b"WEBVTT\n\n00:00.000 --> 00:01.000 region:hall\nA"]
        for raw in inputs:
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                rollup.reconstruct(raw)

    def test_bundle_reopens_no_clobber(self):
        with tempfile.TemporaryDirectory() as folder:
            dst = Path(folder) / "captions.zip"
            cmd = [sys.executable, str(HERE / "rollup.py"), str(HERE / "examples/harbor.vtt"),
                   "-f", "bundle", "-o", str(dst)]
            subprocess.run(cmd, check=True, capture_output=True)
            before = dst.read_bytes()
            with zipfile.ZipFile(dst) as archive:
                self.assertEqual(archive.read("transcript.txt"), (HERE / "examples/harbor.txt").read_bytes())
                saved = rollup.read_windows(archive.read("captions.srt"))
                self.assertEqual(len(saved), 5)
                self.assertEqual((saved[-1].start, saved[-1].end), (5500, 6500))
            self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
            self.assertEqual(dst.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
