import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction

from cue_loom import Cue, TimeMap, inspect, parse, render, UTF8_BOM

ROOT = Path(__file__).resolve().parents[1]


def run(*args):
    return subprocess.run([sys.executable, str(ROOT / "cue_loom.py"), *args],
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE)


class Timings(unittest.TestCase):
    def test_distinct_slopes_and_constant_tails(self):
        m = TimeMap([(500,500), (2000,2600), (4000,3800)])
        self.assertEqual([m.point(x)["target_ms"] for x in (0,500,1500,2000,2500,4000,4700)],
                         [0,500,1900,2600,2900,3800,4500])

    def test_half_and_large_exactness(self):
        n = 10**19
        m = TimeMap([(0,n),(4,n+2)])
        self.assertEqual(m.point(1)["target_ms"], n+1)
        self.assertEqual(Fraction(m.point(1)["exact_ms"]), Fraction(n*2+1,2))
        self.assertEqual(m.point(3)["target_ms"], n+2)

    def test_bad_maps(self):
        for pairs in ([], [(2,3),(2,4)], [(1,2),(3,1)], [(1,1),(2,1)], [(-1,2)]):
            with self.subTest(pairs=pairs), self.assertRaises(ValueError):
                TimeMap(pairs)

    def test_source_structure(self):
        for data in (b"",b"9\ninvalid\nwords",b"1\n00:00:00,000 --> 00:00:01,000\n",
                     b"1\n00:00:00,000 --> 00:00:01,000\na\n2\n00:00:01,000 --> 00:00:02,000\nb",
                     b"1\n00:00:00,000 --> 00:00:01,000\n\xff"):
            with self.subTest(data=data), self.assertRaises(ValueError):
                parse(data)

    def test_collision_counts_against_pair_oracle(self):
        rng = random.Random(3343)
        cues = []
        for i in range(200):
            start = rng.randrange(100)
            cues.append(Cue(str(i), start, start+rng.randrange(1,18), ()))
        rows, diagnostics = inspect(cues, TimeMap([(0,0),(100,27)]))
        intervals = [(r["start"]["target_ms"], r["end"]["target_ms"]) for r in rows]
        pairs = sum(max(a,c)<min(b,d) for i,(a,b) in enumerate(intervals) for c,d in intervals[:i])
        self.assertEqual(sum(x["overlapping_prior_count"] for x in diagnostics if x["kind"]=="overlap"), pairs)
        self.assertEqual(sum(a==b for a,b in intervals), sum(x["kind"]=="collapsed" for x in diagnostics))

    def test_byte_identity_and_real_edit(self):
        source = UTF8_BOM + ("\r\n 02 \r000:00:01,000\t-->  000:00:01,500  \r\n"
                              "<i>保留</i> → 00:00:01,000\n[…]\u2028—  ").encode()
        s,b,c = parse(source)
        for shift in (0,500):
            rows,_ = inspect(c, TimeMap([(0,shift)]))
            expected = source.replace(b"01,500  \r", b"02,000  \r").replace(
                b"01,000\t", b"01,500\t") if shift else source
            self.assertEqual(render(s,b,c,rows), expected)


class Workflow(unittest.TestCase):
    def test_saved_export_reopen_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "new.srt"
            args = [ROOT/"examples/rough-cut.srt",ROOT/"examples/claps.csv"]
            preview = run(*args,"--dry-run")
            self.assertEqual(preview.returncode,0,preview.stderr)
            self.assertEqual(list(Path(tmp).iterdir()),[])
            exported = run(*args,"--output",p)
            self.assertEqual(exported.returncode,0,exported.stderr)
            self.assertEqual(json.loads(preview.stdout)["cues"],json.loads(exported.stdout)["cues"])
            self.assertEqual(p.read_bytes(),(ROOT/"evidence/final-cut.srt").read_bytes())
            self.assertEqual(run(*args,"--output",p).returncode,2)
            self.assertEqual(list(Path(tmp).iterdir()),[p])

    def test_negative_and_collapsed_block_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/"new.srt"
            m = Path(tmp)/"negative.csv"
            m.write_text("source_ms,target_ms\n100,0\n")
            for points,kind in ((m,"before_zero"),(ROOT/"examples/compression.csv","collapsed")):
                r = run(ROOT/"examples/compressed.srt",points,"--output",p)
                self.assertEqual(r.returncode,3,r.stderr)
                self.assertIn(kind,[i["kind"] for i in json.loads(r.stdout)["diagnostics"]])
                self.assertFalse(p.exists())
