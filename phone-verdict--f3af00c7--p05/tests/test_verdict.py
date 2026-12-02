import csv
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from alignment import align
from grid_io import Grid,GridError,Interval, Tier, parse_grid,read_grid,write_grid
from phone_verdict import make_report, boundary_status


def tier(labels, edges):
    return Tier('IntervalTier','phones',F(edges[0]),F(edges[-1]),
                tuple(Interval(F(a),F(b),l) for a,b,l in zip(edges,edges[1:],labels)))


def brute_paths(n,m):
    if not n and not m:
        yield ()
    if n:
        for p in brute_paths(n-1,m):
            yield p+((n-1,None),)
    if m:
        for p in brute_paths(n,m-1):
            yield p+((None,m-1),)
    if n and m:
        for p in brute_paths(n-1,m-1):
            yield p+((n-1,m-1),)


def score(path,r,c):
    pairs = [(r[i],c[j]) for i,j in path if i is not None and j is not None]
    return (len(path)-len(pairs)+sum(a.label!=b.label for a,b in pairs),
            sum(abs(a.start-b.start)+abs(a.end-b.end) for a,b in pairs))


def rows(p):
    with p.open(encoding='utf8',newline='') as f:
        return list(csv.DictReader(f,delimiter='\t'))


class Verify(unittest.TestCase):
    def test_exhaustive_optimal_paths_and_boundaries(self):
        grids = [tier(seq,[F(i, n)*6 for i in range(n+1)]).items
                 for n in (1,2,3) for seq in product(['a','s'],repeat=n)]
        for r,c in product(grids,repeat=2):
            costs = [(score(p,r,c),p) for p in brute_paths(len(r),len(c))]
            best = min(cost for cost,_ in costs)
            paths = [p for cost,p in costs if cost==best]
            a = align(r,c)
            self.assertEqual((a.edits,a.time_cost),best)
            self.assertEqual(a.multiple,len(paths)>1)
            self.assertIn(tuple(a.pairs),paths)
            self.assertEqual(a.ref_options,[{j for p in paths for i,j in p if i==k} for k in range(len(r))])
            self.assertEqual(a.cand_options,[{i for p in paths for i,j in p if j==k} for k in range(len(c))])
            common = set.intersection(*(set(p) for p in paths))
            for i in range(len(r)-1):
                expected = [j for j in range(len(c)-1) if (i,j) in common and (i+1,j+1) in common
                            and [r[i].label,r[i+1].label]==[c[j].label,c[j+1].label]]
                self.assertEqual(boundary_status(i,r,c,a.ref_options)[0],next(iter(expected),None))

    def test_mixed_text_encoding_and_escaping(self):
        source = '''"ooTextFile"
"TextGrid" 0 2 ! 198 "fake"
<exists> 2
"TextTier" "events" 0 2 1 .5 "a ! ""b"""
item [77]: "IntervalTier" "音素" 0 2 2
0 1e0 "" 1 2 "line
two"
'''
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'mixed.TextGrid'
            path.write_bytes(source.encode('utf-16'))
            g = read_grid(path)
            self.assertEqual(g.tiers[0].items[0][1],'a ! "b"')
            self.assertEqual(g.select('音素').items[1].label,'line\ntwo')
            write_grid(g,path)
            self.assertEqual(read_grid(path),g)
            with self.assertRaisesRegex(GridError,'点层'):
                g.select('events')
            with self.assertRaisesRegex(GridError,'不连续'):
                parse_grid(source.replace('1 2 "line','1.1 2 "line'))
            with self.assertRaisesRegex(GridError,'末尾'):
                parse_grid(source+' 55')

    def test_insertion_deletion_substitution_and_tie(self):
        r = tier('abccz',[0,1,2,3,4,5])
        c = tier(['a','b','','c','c','x'],[0,1,'1.9',2,3,4,5])
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            for t,u,op in [(r,c,'insert'),(c,r,'delete')]:
                s = make_report(t,u,F(0),d)
                self.assertEqual(s['measured'],2)
                self.assertEqual(s['representative_operations'][op],1)
                statuses = [row['status'] for row in rows(d/'boundaries.tsv')]
                self.assertIn('label_substitution',statuses)
                self.assertIn('intervening_phone',statuses)
            s = make_report(tier('xaa',[0,2,3,4]),tier('xa',[0,2,4]),F(0),d)
            self.assertTrue(s['multiple_optimal_paths'])
            self.assertEqual(s['measured'],0)
            self.assertIn('ambiguous',[row['kind'] for row in rows(d/'queue.tsv')])

    def test_demo_and_threshold(self):
        r = read_grid(ROOT/'examples/reference.TextGrid').select('phones')
        c = read_grid(ROOT/'examples/candidate.TextGrid').select('phones')
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            s = make_report(r,c,F(44),d)
            self.assertEqual((s['measured'],s['over_threshold']),(5,2))
            b = rows(d/'boundaries.tsv')
            self.assertEqual([row['cand_minus_ref_ms'] for row in b],['-12','-44','-46','-8.125','-85.125'])
            review = read_grid(d/'review.TextGrid')
            self.assertEqual(review.tiers[0].items,r.items)
            self.assertEqual([t for t,_ in review.tiers[-1].items],[F('.46'),F('.775')])

    def test_cli_recovery_and_preservation(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)/'export'
            cmd = [sys.executable,str(ROOT/'phone_verdict.py'),str(ROOT/'examples/reference.TextGrid'),
                   str(ROOT/'examples/candidate.TextGrid'),'--out',str(out)]
            bad = subprocess.run(cmd+['--cand-tier','wrong'],capture_output=True,text=True)
            self.assertEqual(bad.returncode,2)
            self.assertIn('phones',bad.stderr)
            self.assertFalse(out.exists())
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            before = {p.name:p.read_bytes() for p in out.iterdir()}
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
            self.assertEqual(before,{p.name:p.read_bytes() for p in out.iterdir()})
