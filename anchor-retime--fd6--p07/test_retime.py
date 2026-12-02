import csv
from decimal import Decimal, ROUND_HALF_UP, localcontext
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

from retime import Problem, Warp, format_like, read_anchors, retime

ROOT = Path(__file__).resolve().parent
LANDMARKS = [(0,1000), (6000,8500), (12000,14500)]
IDENTITY = [(0,0), (10000000,10000000)]


class TimingTests(unittest.TestCase):
    def test_release_and_fields(self):
        src = (ROOT / "examples/river.vtt").read_text()
        expected = (ROOT / "evidence/river-release.vtt").read_text()
        actual, report = retime(src, LANDMARKS, details=True)
        self.assertEqual(actual, expected)
        self.assertEqual((report["cues"], report["crossing_cues"], report["overlap_starts"]), (4,1,1))
        self.assertEqual(report["cue_timings"][1]["inline_ms"], [[5200,7500],[6000,8500],[7400,9900]])
        self.assertEqual([(b["marks"],b["cue_spans"]) for b in report["bands"]], [(0,0),(4,2),(8,3),(0,0)])
        reopened, reread = retime(actual, IDENTITY, details=True)
        self.assertEqual(actual, reopened)
        for after, before in zip(reread["cue_timings"], report["cue_timings"], strict=True):
            self.assertEqual(after["source_ms"], before["target_ms"])
            self.assertEqual(after["id"], before["id"])

    def test_byte_exact_structure_changes_only_timing_tokens(self):
        src = "\ufeffWEBVTT Mixed\r\n\rNOTE hi <00:03.000>\r\r\nSTYLE\r\n::cue {color:red}\n\nREGION\nid:dock\n\n识别\r00:00.000\t--> \t000:00:04.000 align:start\r\n<v A><ruby>雪<rt>yuki</rt></ruby> &lt;00:02.000&gt; <00:02.000>終</v>"
        expected = src.replace("00:00.000\t", "00:01.000\t").replace("000:00:04.000", "000:00:06.000").replace(" <00:02.000>終", " <00:03.500>終")
        self.assertEqual(retime(src, LANDMARKS)[0], expected)
        self.assertEqual(retime(src, IDENTITY)[0].encode(), src.encode())

    def test_directive_looking_identifiers(self):
        for id_ in ["NOTE", "STYLE", "REGION", "NOTE by technician", "NOTEBOOK"]:
            with self.subTest(id=id_):
                _, report = retime(f"WEBVTT\n\n{id_}\n00:00.000 --> 00:01.000\nx", LANDMARKS, details=True)
                self.assertEqual(report["cue_timings"][0]["id"], id_)

    def test_source_order_and_input_grammar(self):
        inputs = {
            "signature": "WEBVTTBAD",
            "timing_line": "WEBVTT\n\n60:00.000 --> 00:01.000",
            "header_separator": "WEBVTT\n00:00.000 --> 00:01.000",
            "cue_order": "WEBVTT\n\n00:01.000 --> 00:02.000\n\n00:00.999 --> 00:02.000",
            "inline_order": "WEBVTT\n\n00:01.000 --> 00:02.000\n<00:01.999><00:01.998>",
            "inline_syntax": "WEBVTT\n\n00:01.000 --> 00:02.000\n<00:01.99>",
            "hls_map": "WEBVTT\nX-TIMESTAMP-MAP=LOCAL:00:00:00.000,MPEGTS:0\n",
            "payload_arrow": "WEBVTT\n\n00:00.000 --> 00:01.000\na\n00:01.000 --> 00:02.000",
            "late_block": "WEBVTT\n\n00:00.000 --> 00:01.000\nx\n\nSTYLE\n::cue{}",
            "block_arrow": "WEBVTT\n\nNOTE\nremember\n00:01.000 --> 00:02.000",
        }
        for code, data in inputs.items():
            with self.subTest(code=code), self.assertRaises(Problem) as fail:
                retime(data, IDENTITY)
            self.assertEqual(fail.exception.code, code)

    def test_boundaries_and_exterior(self):
        source = "WEBVTT\n\n00:01.000 --> 00:05.000\n<00:02.000>x<00:03.000>y<00:04.000>z"
        anchors = [(2000,3000), (4000,7000)]
        with self.assertRaisesRegex(Problem, "before anchor"):
            retime(source, anchors)
        offset, a = retime(source, anchors, "offset", True)
        extended, b = retime(source, anchors, "extend", True)
        self.assertIn("00:02.000 --> 00:08.000", offset)
        self.assertIn("00:01.000 --> 00:09.000", extended)
        self.assertEqual([band["cue_spans"] for band in a["bands"]], [1,1,1])
        self.assertEqual([band["marks"] for band in b["bands"]], [1,3,1])
        with self.assertRaisesRegex(Problem, "before zero"):
            retime(source, [(2000,100), (4000,4100)], "extend")

    def test_identical_times_remain_shared_and_ties_round_up(self):
        data = "WEBVTT\n\n00:00.000 --> 00:00.003\nx\n\n00:00.003 --> 00:00.005\ny"
        text, report = retime(data, [(0,0), (6,3)])
        self.assertIn("00:00.002 --> 00:00.003", text)
        self.assertEqual(report["overlap_starts"], 0)

    def test_collapse_cannot_change_duration_word_or_overlap(self):
        for cues in ["00:00.001 --> 00:00.002",
                     "00:00.000 --> 00:00.020\n<00:00.001>x",
                     "00:00.000 --> 00:00.020\nx\n\n00:00.019 --> 00:00.040\ny"]:
            with self.subTest(cues=cues), self.assertRaisesRegex(Problem, "both round to"):
                retime("WEBVTT\n\n" + cues, [(0,0),(100,10)])

    def test_all_traversed_segments_and_empty_track(self):
        anchors = [(i,i) for i in (0,1000,2000,3000,4000)]
        data = "WEBVTT\n\n00:01.000 --> 00:04.000"
        _, report = retime(data, anchors)
        self.assertEqual([b["cue_spans"] for b in report["bands"]], [0,0,1,1,1,0])
        self.assertEqual(retime("WEBVTT\r\n\r\n", anchors)[1]["cues"], 0)

    def test_long_hours_and_hour_crossing(self):
        self.assertEqual(format_like(3600000, "00:00.000"), "01:00:00.000")
        self.assertEqual(format_like(999*3600000+1, "00:00:00.000"), "999:00:00.001")

    def test_decimal_reference_randomized(self):
        rng = random.Random(719)
        with localcontext() as ctx:
            ctx.prec = 64
            for _ in range(100):
                offset = rng.randrange(10**16,10**17)
                a = (0,offset)
                b = (rng.randrange(10,1000), offset+rng.randrange(1000,4000))
                c = (b[0]+rng.randrange(10,1000), b[1]+rng.randrange(1000,4000))
                warp = Warp([a,b,c], "reject")
                for t in rng.sample(range(c[0]), min(c[0], 32)):
                    left,right = (a,b) if t <= b[0] else (b,c)
                    expect = Decimal(left[1]) + Decimal(t-left[0])*(right[1]-left[1])/(right[0]-left[0])
                    stamp = format_like(t,"00:00.000")
                    self.assertEqual(warp.mark(stamp,"test")[1], int(expect.to_integral_value(rounding=ROUND_HALF_UP)))

    def test_anchor_csv(self):
        self.assertEqual(read_anchors("source_ms,target_ms\r\n0,1\r\n\r\n10,15\r\n"), [(0,1),(10,15)])
        for rows in ["", "1,2", "1,2\n1,3", "1,2\n2,2", "1,2\n2,1", "-1,0\n1,2", '0,0\n"1,2', "0,3,2"]:
            with self.subTest(rows=rows), self.assertRaises((Problem,csv.Error)):
                read_anchors("source_ms,target_ms\n" + rows)


class CommandTests(unittest.TestCase):
    def cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT/"retime.py"), *map(str,args)],
                              capture_output=True, text=True)

    def test_end_to_end_replace_and_recovery(self):
        src, anchors = ROOT/"examples/river.vtt", ROOT/"examples/landmarks.csv"
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)/"delivered.vtt"
            checked = self.cli("check",src,anchors,"--json","--details")
            self.assertEqual(json.loads(checked.stdout)["cues"],4)
            self.assertFalse(out.exists())
            applied = self.cli("apply",src,anchors,out,"--json","--details")
            self.assertEqual(applied.returncode,0)
            a,b = json.loads(checked.stdout), json.loads(applied.stdout)
            a.pop("mode"); b.pop("mode")
            self.assertEqual(a,b)
            self.assertEqual(out.read_bytes(), (ROOT/"evidence/river-release.vtt").read_bytes())
            existing = self.cli("apply",src,anchors,out,"--json")
            self.assertEqual(json.loads(existing.stderr)["error"],"output_exists")
            saved = out.read_bytes()
            bad = Path(directory)/"bad.csv"
            bad.write_text("source_ms,target_ms\n0,0\n12000,1")
            failure = self.cli("apply", src,bad,out,"--replace","--json")
            self.assertEqual(failure.returncode,2)
            self.assertEqual(json.loads(failure.stderr)["error"],"collision")
            self.assertEqual(out.read_bytes(),saved)
            self.assertEqual(self.cli("apply",src,anchors,out,"--replace").returncode,0)
            self.assertEqual(list(Path(directory).glob(".anchor-*")),[])

    def test_aliases_missing_and_symlinks(self):
        src, anchors = ROOT/"examples/river.vtt", ROOT/"examples/landmarks.csv"
        for target in (src,anchors):
            r = self.cli("apply",src,anchors,target,"--replace","--json")
            self.assertEqual(json.loads(r.stderr)["error"],"output_alias")
        self.assertEqual(self.cli("check",src,"no such file").returncode,1)
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)/"alias"
            out.symlink_to(src)
            self.assertEqual(self.cli("apply",src,anchors,out,"--replace").returncode,2)
            self.assertTrue(out.is_symlink())

if __name__ == "__main__":
    unittest.main()
