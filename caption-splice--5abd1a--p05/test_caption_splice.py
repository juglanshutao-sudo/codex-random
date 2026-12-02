import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

import caption_splice as cs

ROOT = Path(__file__).parent


class ConformTest(unittest.TestCase):
    def test_exhaustive_oracle_on_random_multitracks(self):
        rng = random.Random(5)
        for _ in range(180):
            spans = [sorted(rng.sample(range(28), 2)) for _ in range(12)]
            windows = [sorted(rng.sample(range(28), 2)) for _ in range(4)]
            cues = [cs.Cue(i, "22", a*cs.MS, b*cs.MS, str(i)) for i, (a, b) in enumerate(spans, 1)]
            cuts = [cs.Cut(i, "", a*cs.MS, b*cs.MS) for i, (a, b) in enumerate(windows, 1)]
            text, report = cs.conform(cues, cuts, [])
            timeline = [(seg, tick) for seg, (a,b) in enumerate(windows, 1) for tick in range(a,b)]
            expected = [(i, t, seg) for t, (seg, source) in enumerate(timeline)
                        for i, (a, b) in enumerate(spans, 1) if a <= source < b]
            recovered = []
            decoded = cs.parse_srt(text)
            self.assertEqual(len(decoded), len(report["cues"]))
            for cue, record in zip(decoded, report["cues"]):
                for t in range(cue.start//cs.MS, cue.end//cs.MS):
                    recovered.append((int(cue.text), t, record["segment"]))
            self.assertCountEqual(recovered, expected)

    def test_fractions_accumulate_before_rounding(self):
        cuts, _ = cs.parse_cuts("0,0.0004,x\n"*10, None)
        text, report = cs.conform([cs.Cue(1, "1", 0, cs.SCALE, "x")], cuts, [])
        self.assertEqual(report["duration_s"], "0.004")
        self.assertEqual(len(report["collapsed"]), 6)
        self.assertEqual([(x.start//cs.MS, x.end//cs.MS) for x in cs.parse_srt(text)],
                         [(i,i+1) for i in range(4)])

    def test_unicode_multiline_and_caption_ids(self):
        srt = "007\r\n00:00:00,001 --> 00:00:00,003\r\n  底片\r\n<i>🕰</i>\r\n"
        cue = cs.parse_srt(srt)[0]
        self.assertEqual(cue.number, "007")
        self.assertEqual(cue.text, "  底片\n<i>🕰</i>")

    def test_bad_sources(self):
        for text in ["1", "1\n00:00:60,010 --> 00:00:00,000\nx",
                     "2\n00:00:02,000 --> 00:00:02,000\nx",
                     "3\n00:00:00,000 --> 00:00:01,000\n",
                     "1\n00:00:00,000 --> 00:00:01,000\nx\n2\n00:00:01,000 --> 00:00:02,000\ny"]:
            with self.subTest(text=text), self.assertRaisesRegex(cs.InputError, "SRT line"):
                cs.parse_srt(text)

    def test_bad_edits_and_bounds(self):
        for text in ["0,1", '0,2,"open', "1,0,reverse", "1,,marker", "-1,2,neg",
                     "0,NaN,not a duration", "0,5.001,beyond media"]:
            with self.subTest(text=text), self.assertRaises(cs.InputError):
                cs.parse_cuts(text, 5*cs.SCALE)

    def test_silent_segment_and_boundary_touch(self):
        cues = [cs.Cue(1, "1", cs.SCALE, 2*cs.SCALE, "outside")]
        cuts, markers = cs.parse_cuts(",1,opening\n2,3,tail\n", None)
        srt, report = cs.conform(cues, cuts, markers)
        self.assertEqual(srt, "")
        self.assertEqual(report["duration_s"], "2")
        self.assertEqual(report["source_ordinals_without_output"], [1])


class CliTest(unittest.TestCase):
    def invoke(self, *args):
        return subprocess.run([sys.executable, str(ROOT/"caption_splice.py"), *map(str,args)],
                              capture_output=True, text=True)

    def test_full_workflow_and_overwrite_protection(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/"new"
            args = [ROOT/"examples/meter.srt", ROOT/"examples/highlights.csv"]
            self.assertEqual(self.invoke("check", *args, "--duration", "10").returncode, 0)
            result = self.invoke("export", *args, out)
            self.assertEqual(result.returncode, 0, result.stderr)
            srt = (out/"edited.srt").read_bytes()
            report = json.loads((out/"provenance.json").read_text())
            expected = [(4,500,2500), (1,3500,5300), (2,5500,6000), (3,6000,6750),
                        (3,6750,7500), (4,7750,9750)]
            self.assertEqual([(r["source_ordinal"], *r["srt_ms"]) for r in report["cues"]], expected)
            self.assertEqual(report["output_sha256"], hashlib.sha256(srt).hexdigest())
            self.assertEqual(srt, (ROOT/"examples/expected/edited.srt").read_bytes())
            self.assertEqual(self.invoke("export", *args, out).returncode, 2)
            self.assertEqual(srt, (out/"edited.srt").read_bytes())

    def test_locate_seam_end_and_rounded_submillisecond_text(self):
        args = [ROOT/"examples/meter.srt", ROOT/"examples/highlights.csv"]
        seam = self.invoke("locate", *args, "--at", "6.75")
        self.assertEqual(seam.returncode, 0, seam.stderr)
        point = json.loads(seam.stdout)
        self.assertEqual((point["segment"], point["source_s"]), (4, "6.25"))
        self.assertEqual([r["output_id"] for r in point["visible_srt_cues"]], [5])
        silent = self.invoke("locate", *args, "--at", "0")
        self.assertEqual(json.loads(silent.stdout)["visible_srt_cues"], [])
        self.assertEqual(self.invoke("locate", *args, "--at", "9.75").returncode, 2)
        cuts, markers = cs.parse_cuts("0,1.0004,a\n10,11,b", None)
        cues = [cs.Cue(1, "22", 10*cs.SCALE, 11*cs.SCALE, "Next shot")]
        _, report = cs.conform(cues, cuts, markers)
        point = cs.locate(cues, cuts, report, cs.seconds("1.0002","at"))
        self.assertEqual(point["segment"], 1)
        self.assertEqual(point["visible_srt_cues"][0]["segment"], 2)

    def test_input_error_does_not_publish(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp)/"broken.srt"
            src.write_bytes(b"\xff")
            out = Path(tmp)/"new"
            result = self.invoke("export", src, ROOT/"examples/highlights.csv", out)
            self.assertEqual(result.returncode, 2)
            self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()
