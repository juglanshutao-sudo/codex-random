import json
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
                         ["Mei: Radio check.", "Mei: Ready now.", "Ready now.",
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

    def test_multiline_voice_and_unlabelled_carry(self):
        src = vtt((0, 1000, "<v Aya>Ready\nGo</v>"),
                  (1000, 2000, "Go\n<v Aya>Look</v>"),
                  (2000, 3000, "<v Aya>Look\nNow</v>"))
        r = rollup.reconstruct(src)
        self.assertEqual([x["text"] for x in r["lines"]],
                         ["Aya: Ready", "Aya: Go", "Aya: Look", "Aya: Now"])
        self.assertEqual([w["carried"] for w in r["windows"]], [0, 1, 1])

    def test_conflicting_voice_after_unlabelled_observation(self):
        src = vtt((0, 1000, "<v Aya>First\nGo</v>"), (1000, 1020, "Go"),
                  (1020, 2000, "<v Bea>Go\nNow</v>"))
        r = rollup.reconstruct(src)
        self.assertEqual([x["text"] for x in r["lines"]],
                         ["Aya: First", "Aya: Go", "Bea: Go", "Bea: Now"])

    def test_inline_voice_and_literal_srt_roundtrip(self):
        src = vtt((0, 1000, "<v Aya>Read</v> <v Ren>&lt;i&gt;now&lt;/i&gt; &amp; then</v>"))
        r = rollup.reconstruct(src)
        expected = "Aya: Read Ren: <i>now</i> & then\n"
        out = rollup.files(r)
        self.assertEqual(out["transcript.txt"], expected)
        self.assertIn("&lt;i&gt;now&lt;/i&gt; &amp; then", out["captions.srt"])
        self.assertEqual(rollup.files(rollup.reconstruct(out["captions.srt"].encode()))
                         ["transcript.txt"], expected)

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

    def test_review_workflow(self):
        source = HERE / "examples/radio.vtt"
        base = [sys.executable, str(HERE / "rollup.py"), str(source)]
        with tempfile.TemporaryDirectory() as folder:
            review_path = Path(folder) / "decisions.json"
            def run(*args):
                return subprocess.run(base + list(map(str, args)), capture_output=True, text=True)
            self.assertEqual(run("-f", "review", "-o", review_path).returncode, 0)
            sheet = json.loads(review_path.read_text())
            self.assertEqual([w["suggested"] for w in sheet["windows"]], ["repeat", "hold"])
            wait_output = Path(folder) / "pending.zip"
            attempt = run("--decisions", review_path, "--require-reviewed", "-f", "bundle", "-o", wait_output)
            self.assertEqual(attempt.returncode, 2)
            self.assertIn("unresolved", attempt.stderr)
            self.assertFalse(wait_output.exists())
            sheet["windows"][0]["decision"] = "hold"
            sheet["windows"][1]["decision"] = "repeat"
            review_path.write_text(json.dumps(sheet))
            result = run("--decisions", review_path, "--require-reviewed", "-f", "audit")
            self.assertEqual(result.returncode, 0, result.stderr)
            audit = json.loads(result.stdout)
            self.assertEqual([r["text"] for r in audit["lines"]], ["Mei: Stand by.", "Lou: Copy.", "Lou: Copy."])
            self.assertEqual(audit["windows"][1]["carried"], 1)
            self.assertEqual(audit["windows"][-1]["decision"], "repeat")
            self.assertEqual(audit["cues"][-1]["start_ms"], 4000)
            self.assertIn("differs", run("--decisions", review_path, "--gap-ms", "1").stderr)
            sheet["source_sha256"] = "old"
            review_path.write_text(json.dumps(sheet))
            stale = run("--decisions", review_path)
            self.assertEqual(stale.returncode, 2)
            self.assertIn("SHA-256", stale.stderr)

    def test_dependent_speaker_decisions_remain_replayable(self):
        source = vtt((0, 1000, "<v Aya>Go</v>"), (1000, 2000, "Go"),
                     (2000, 3000, "<v Bo>Go</v>"))
        sheet = rollup.worksheet(rollup.reconstruct(source))
        self.assertEqual([w["window"] for w in sheet["windows"]], [2, 3])
        for row, answer in zip(sheet["windows"], ["hold", "repeat"]):
            row["decision"] = answer
        fixed = rollup.reconstruct(source, sheet=sheet)
        self.assertEqual([r["text"] for r in fixed["lines"]], ["Aya: Go", "Bo: Go"])
        self.assertIn("different speakers", fixed["windows"][2]["review"])
        self.assertEqual(fixed, rollup.reconstruct(source, sheet=rollup.worksheet(fixed)))
        sheet["windows"][1]["decision"] = None
        valid = rollup.reconstruct(source, sheet=sheet)
        self.assertEqual([w["window"] for w in rollup.worksheet(valid)["windows"]], [2])
        sheet["windows"][1]["decision"] = "hold"
        with self.assertRaisesRegex(ValueError, "window 3.*different speakers"):
            rollup.reconstruct(source, sheet=sheet)

    def test_newly_ambiguous_rows_require_a_refreshed_worksheet(self):
        source = vtt((0, 1000, "<v Aya>Go</v>"), (1000, 1010, "Go"),
                     (1010, 2000, "<v Bo>Go</v>"))
        sheet = rollup.worksheet(rollup.reconstruct(source))
        self.assertEqual([w["window"] for w in sheet["windows"]], [2])
        sheet["windows"][0]["decision"] = "repeat"
        with self.assertRaisesRegex(ValueError, "non-ambiguous or absent"):
            rollup.reconstruct(source, sheet=dict(sheet, windows=[
                *sheet["windows"], {"window": 3, "decision": "repeat"}]))
        revised = rollup.worksheet(rollup.reconstruct(source, sheet=sheet))
        self.assertEqual([(w["window"], w["decision"]) for w in revised["windows"]],
                         [(2, "repeat"), (3, None)])
        revised["windows"][1]["decision"] = "hold"
        fixed = rollup.reconstruct(source, sheet=revised)
        self.assertEqual([r["text"] for r in fixed["lines"]], ["Aya: Go", "Bo: Go"])
        self.assertEqual(fixed["windows"][2]["carried"], 1)
        self.assertEqual(fixed, rollup.reconstruct(source, sheet=rollup.worksheet(fixed)))
        legacy = dict(revised)
        del legacy["generated_with"]
        self.assertEqual(fixed, rollup.reconstruct(source, sheet=legacy))

    def test_invalid_or_unrelated_review_decisions(self):
        src = vtt((0, 900, "Go"), (900, 1900, "Go"))
        sheet = rollup.worksheet(rollup.reconstruct(src))
        for rows in ([{"window": 1, "decision": "hold"}],
                     [{"window": 2, "decision": "drop"}],
                     [{"window": 2, "decision": "hold"}] * 2):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                rollup.reconstruct(src, sheet=dict(sheet, windows=rows))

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
