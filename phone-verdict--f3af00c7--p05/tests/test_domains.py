import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from grid_io import read_grid


def grid_text(lo='1', hi='2'):
    return f'''"ooTextFile"
"TextGrid"
{lo} {hi} <exists> 1
"IntervalTier" "phones" 1.25 1.75 2
1.25 1.5 "a"
1.5 1.75 "b"
'''


def compare(r,c,out,*args):
    return subprocess.run([sys.executable, str(ROOT/'phone_verdict.py'),str(r),str(c),
                           '--out',str(out),*args],capture_output=True,text=True)


class Domains(unittest.TestCase):
    def test_reviewers_input_reject_then_retry(self):
        text = (ROOT/'examples/candidate.TextGrid').read_text()
        with tempfile.TemporaryDirectory() as d:
            src,out=Path(d)/'input.TextGrid',Path(d)/'review'
            src.write_text(text.replace('0.827875','0.5',1))
            bad=compare(src,src,out)
            self.assertEqual(bad.returncode,2)
            self.assertIn('0.827875',bad.stderr)
            self.assertFalse(out.exists())
            src.write_text(text)
            self.assertEqual(compare(src,src,out).returncode,0)
            self.assertEqual(read_grid(out/'review.TextGrid').end,read_grid(src).end)

    def test_nested_domain_preserves_global_and_tier(self):
        with tempfile.TemporaryDirectory() as d:
            r,c,out=Path(d)/'r',Path(d)/'c',Path(d)/'report'
            r.write_text(grid_text())
            c.write_text(grid_text().replace('1.5 ','1.6 '))
            p=compare(r,c,out)
            self.assertEqual(p.returncode,0,p.stderr)
            g=read_grid(out/'review.TextGrid')
            original=read_grid(r)
            self.assertEqual((g.start,g.end),(original.start,original.end))
            for t in g.tiers[:2]:
                self.assertEqual((t.start,t.end),(original.tiers[0].start,original.tiers[0].end))
            self.assertEqual(g.tiers[2].items[0][0],original.tiers[0].items[0].end)
            self.assertEqual(json.loads((out/'summary.json').read_text())['measured'],1)

    def test_domain_mismatch_on_one_side(self):
        with tempfile.TemporaryDirectory() as d:
            r,c,out=Path(d)/'r',Path(d)/'c',Path(d)/'out'
            r.write_text(grid_text())
            for candidate in [grid_text('1','2.5'),grid_text().replace('1.25','1.3'),grid_text('1.3','2')]:
                c.write_text(candidate)
                self.assertEqual(compare(r,c,out).returncode,2)
                self.assertFalse(out.exists())
