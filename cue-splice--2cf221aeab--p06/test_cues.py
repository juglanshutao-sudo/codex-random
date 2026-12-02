import csv
import io
import json
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from cue_splice import reconform
from timecode import CLOCKS


class CueTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.cues, self.edits, self.output = [self.base / p for p in ("c.csv", "e.csv", "out.zip")]

    def run_tool(self, cues, edits):
        return subprocess.run([sys.executable, "-B", "cue_splice.py", "--rate", "29.97df",
                               str(cues), str(edits), str(self.output)], capture_output=True)

    def test_cli_and_reopen(self):
        paths = ("examples/cues.csv", "examples/edits.csv")
        self.assertEqual(self.run_tool(*paths).returncode, 0)
        with ZipFile(self.output) as z:
            for entry in z.namelist():
                self.assertEqual(z.read(entry), Path("evidence", entry).read_bytes())
            rows = list(csv.DictReader(io.StringIO(z.read("prompts.csv").decode())))
            self.assertEqual([(r["cue"], r["record_tc"]) for r in rows],
                             [("V4", "00:00:00;00"), ("LX1", "00:02:00;02"), ("LX2", "00:02:00;03"),
                              ("SFX", "00:02:00;04"), ("LX2", "00:10:00;00"), ("SFX", "00:10:00;01")])
        before = self.output.read_bytes()
        self.assertNotEqual(self.run_tool(*paths).returncode, 0)
        self.assertEqual(self.output.read_bytes(), before)

    def test_timecodes(self):
        for clock in CLOCKS.values():
            for f in (0, 1, clock.nominal * 60 - 1, clock.nominal * 60, clock.day - 1):
                self.assertEqual(clock.parse(clock.format(f)), f)
        for label in ("00:01:00;01", "00:00:60;00", "00:01:00:02", "24:00:00;00"):
            with self.assertRaises(ValueError):
                CLOCKS["29.97df"].parse(label)
        self.assertEqual(CLOCKS["59.94df"].format(3600), "00:01:00;04")

    def test_failures_cleanup(self):
        cue_header = "cue,name,source_tc\n"
        seg_header = "segment,source_in,source_out,record_in\n"
        s = "A,00:00:01;00,00:00:02;00,00:00:00;00\n"
        c = "Q,n,00:00:01;01\n"
        for cues, edits, message in ((c+c,s,"duplicate"), (c,s+s.replace("A,", "B,"),"overlap"),
                (c,s.replace("00:00:00;00", "23:59:59;29"),"midnight"), (c, s.replace("02;00", "01;00"),"empty"),
                (c.replace("00:01;01", "01:00;00"),s,"skipped"), ('Q,"x',s,"unexpected")):
            self.cues.write_text(cue_header + cues)
            self.edits.write_text(seg_header + edits)
            run = self.run_tool(self.cues, self.edits)
            self.assertEqual(run.returncode, 2)
            self.assertIn(message, run.stderr.decode())
            self.assertFalse(self.output.exists())

    def test_end_sentinel(self):
        self.cues.write_text("cue,name,source_tc\nQ,x,23:59:59;29\n")
        self.edits.write_text("segment,source_in,source_out,record_in\nlast,23:59:59;29,24:00:00;00,00:00:00;00\n")
        archive = reconform("29.97df", self.cues, self.edits)
        self.assertIn("00:00:00;00", archive["prompts.csv"].decode())

    def test_brute_force_oracle(self):
        rng = random.Random(7612)
        clock = CLOCKS["25"]
        self.cues.write_text("cue,name,source_tc\n" + "".join(f"{i},n,{clock.format(i)}\n" for i in range(160)))
        segments = [(i, rng.randrange(100), rng.randrange(1, 60), 80*i) for i in range(50)]
        self.edits.write_text("segment,source_in,source_out,record_in\n" + "".join(
            f"{i},{clock.format(a)},{clock.format(a+n)},{clock.format(d)}\n" for i,a,n,d in segments))
        expected = sorted((d+t,int(a+t),str(i)) for i,a,n,d in segments for t in range(n))
        files = reconform("25", self.cues, self.edits)
        rows = csv.DictReader(io.StringIO(files["prompts.csv"].decode()))
        self.assertEqual(expected, [(clock.parse(r["record_tc"]), int(r["cue"]), r["segment"]) for r in rows])
        self.assertEqual(json.loads(files["summary.json"])["record_triggers"], len(expected))


if __name__ == "__main__":
    unittest.main(verbosity=2)
