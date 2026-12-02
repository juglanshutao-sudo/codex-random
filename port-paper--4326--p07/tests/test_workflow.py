import csv
import hashlib
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from portpaper import metrics, parse

ROOT = Path(__file__).resolve().parents[1]


class Formats(unittest.TestCase):
    def test_defaults_units_comments(self):
        for form, hz, ohms in [("#", 1e9, 50), ("# r 75 ma kHz", 1e3, 75),
                               ("# s hz", 1, 50), ("#mhz r 2e2", 1e6, 200)]:
            config, (point,) = parse("! comment\n" + form + " ! options\n\n1 0 1 1 2 1 3 0 4 ! data")
            self.assertEqual((point.hz, point.line, config.ohms), (hz,4,ohms))

    def test_rejections(self):
        data = "1 0 0 0 0 0 0 0 0"
        for text in ("", data, "#\n#", "[Version] 2.0", "# hz G ma", "# R 0", "# R",
                     "# S S", "# R nan", "# SQ", "#\n"+data+"\n"+data, "#\nna 0 0 0 0 0 0 0 0",
                     "#\n1 -1 0 0 0 0 0 0 0", "#\n-1 0 0 0 0 0 0 0 0", "#\n1 0 0 0 0",
                     "#\n1 0 nan 0 0 0 0 0 0", "#DB\n1 10000 0 0 0 0 0 0 0",
                     "#DB\n1 -10000 0 0 0 0 0 0 0", "#\n! Port Impedance 50 75\n"+data):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse(text)

    def test_active_reflection(self):
        _, (p,) = parse("# Hz RI\n0 2 0 1 0 0 1 0 0")
        rl, match, delta = metrics(p)
        self.assertAlmostEqual(rl, -6.020599913279624)
        self.assertEqual(match, math.inf)
        self.assertAlmostEqual(delta, math.sqrt(2))


class Cli(unittest.TestCase):
    def call(self, *args):
        return subprocess.run([sys.executable, str(ROOT/"portpaper.py"), *map(str, args)],
                              capture_output=True, text=True)

    def test_archive_and_threshold_equality(self):
        source = ROOT/"fixtures/known-ri.s2p"
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)/"bundle"
            result = self.call(source,target,"--min-rl-db",0,"--max-delta",1)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertIn("3 个频点，0 条",result.stdout)
            _, initial = parse(source.read_text())
            config, final = parse((target/"normalized.s2p").read_text())
            self.assertEqual(config.ohms,75)
            for a,b in zip(initial,final,strict=True):
                self.assertEqual((a.hz,a.s11,a.s12,a.s21,a.s22),(b.hz,b.s11,b.s12,b.s21,b.s22))
            self.assertIn(hashlib.sha256(source.read_bytes()).hexdigest(),(target/"report.md").read_text())
            with (target/"points.csv").open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(rows[0]["rl1_db"],"inf")
            self.assertEqual(rows[1]["reciprocity_abs"],"1")
            self.assertEqual(self.call(source,target).returncode,2)

    def test_failure_leaves_no_bundle(self):
        with tempfile.TemporaryDirectory() as tmp:
            source=Path(tmp)/"bad.s2p"
            source.write_text("#\n1 0 0 0 0 0 0 0 0\n2 9 9 9")
            target=Path(tmp)/"bundle"
            result=self.call(source,target)
            self.assertEqual(result.returncode,2)
            self.assertIn("第 3 行",result.stderr)
            for option in [("--min-rl-db","nan"),("--max-delta","-1")]:
                self.assertEqual(self.call(source,target,*option).returncode,2)
            self.assertEqual(list(Path(tmp).iterdir()),[source])

    def test_measured_witnesses(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)/"report"
            result=self.call(ROOT/"fixtures/thru-100-excerpt.s2p",folder)
            self.assertEqual(result.returncode,0,result.stderr)
            with (folder/"witnesses.csv").open() as f:
                rows=list(csv.DictReader(f))
            self.assertEqual(len(rows),48)
            self.assertEqual(sum(r["metric"]=="reciprocity_abs" for r in rows),34)
            self.assertTrue(any(r["source_line"]=="44" and r["metric"]=="reciprocity_abs" for r in rows))
