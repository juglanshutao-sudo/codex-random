from decimal import Decimal as D
from itertools import combinations_with_replacement
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from decipher import InputError, analyze, plan_probe, probe_score, read_drill


def make_plan(file, config, uncertainty, subset=None):
    drill=read_drill((ROOT/'examples'/file).read_text())
    result=analyze(drill,json.loads((ROOT/'examples'/config).read_text()))
    return plan_probe(result,{h[0] for h in drill.holes},D(uncertainty),subset)


class ProbeTests(unittest.TestCase):
    def test_wide_witness_then_new_measurement(self):
        plan=make_plan('legacy.drl','wide-tolerance.json','.02')
        self.assertEqual((plan['lines'],plan['examined_pairs'],plan['status']),
                         ([7,9],3,'fully_separating'))
        self.assertEqual({p['geometry']:p['squared_mm2'] for p in plan['predictions']},
                         {'G001':'5','G002':'0.05'})
        confirmed=make_plan('legacy.drl','confirmed-after-probe.json','.02')
        self.assertEqual((confirmed['status'],confirmed['geometry_count']),('single_geometry',1))

    def test_translation_and_zero_precision(self):
        p=make_plan('shifted.drl','no-reference.json','0')
        self.assertEqual((p['status'],p['examined_pairs'],p['worst_remaining']),
                         ('identical_distances',3,2))
        self.assertNotIn('lines',p)

    def test_closed_boundary_and_accessible_subset(self):
        p=make_plan('legacy.drl','wide-tolerance.json','.45',[8,7,7])
        self.assertEqual((p['status'],p['lines'],p['worst_remaining']),
                         ('overlapping_intervals',[7,8],2))
        p=make_plan('legacy.drl','wide-tolerance.json','.449999999999999999',[7,8])
        self.assertEqual(p['status'],'fully_separating')
        with self.assertRaises(InputError):
            make_plan('legacy.drl','no-reference.json','.02',[1,7])

    def test_partial_separation_three_surviving_scales(self):
        d=read_drill('T01C.1\nT01\nX0Y0\nX100Y0')
        r=analyze(d,dict(units=['mm'],formats=[[2,1],[2,2],[2,3]],pads=['left']))
        p=plan_probe(r,{3,4},D('.6'),None)
        self.assertEqual((p['status'],p['worst_remaining'],p['separated_geometry_pairs']),
                         ('partially_separating',2,2))

    def test_overlap_counts_match_closed_interval_oracle(self):
        for ds in combinations_with_replacement(range(5),4):
            for tol in (D(0),D('.5'),D(1)):
                intervals=[(max(0,d-tol),d+tol) for d in ds]
                endpoints=[val for pair in intervals for val in pair]
                worst=max(sum(lo<=x<=hi for lo,hi in intervals) for x in endpoints)
                disjoint=sum(hi<lo for i,(_,hi) in enumerate(intervals) for lo,_ in intervals[i+1:])
                score=probe_score([(D(d*d),str(i)) for i,d in enumerate(ds)],tol)
                self.assertEqual(score[:2],(-worst,disjoint))

    def test_minimax_precedes_spread(self):
        coords={'g1':(0,0,0),'g2':(0,0,5),'g3':(0,100,10)}
        groups={g:{'holes':[(i,1,D(x),D(0),D(1)) for i,x in enumerate(xs,1)]} for g,xs in coords.items()}
        r={'groups':groups,'survivors':list(groups)}
        p=plan_probe(r,{1,2,3},D('0.5'),None)
        self.assertEqual((p['lines'],p['worst_remaining']),([2,3],1))

    def test_insufficient_scope_and_no_survivors(self):
        r={'survivors':['G001','G002']}
        self.assertEqual(plan_probe(r,{4},D(0),None)['status'],'insufficient_holes')
        p=plan_probe(r,set(range(1000)),D(0),None)
        self.assertEqual((p['status'],p['examined_pairs']),('scope_required',0))
        self.assertEqual(make_plan('legacy.drl','disagreement.json','.1')['status'],'no_geometry')

    def test_command_line_report_and_scope_diagnostic(self):
        with TemporaryDirectory() as tmp:
            out=Path(tmp)/'fresh'
            base=[sys.executable,'-B',str(ROOT/'decipher.py'),str(ROOT/'examples/legacy.drl'),
                  str(ROOT/'examples/wide-tolerance.json'),'--probe-tolerance-mm','.02']
            done=subprocess.run([*base,'--out',str(out)],capture_output=True,text=True)
            self.assertEqual(done.returncode,0,done.stderr)
            report=json.loads((out/'report.json').read_text())
            self.assertEqual(report['status'],'ambiguous')
            self.assertEqual(report['next_measurement']['lines'],[7,9])
            self.assertIn('L7 / L9',done.stdout)
            error_dir=Path(tmp)/'error'
            done=subprocess.run([*base,'--probe-lines','1','7','--out',str(error_dir)],capture_output=True)
            self.assertEqual(done.returncode,2)
            self.assertEqual(json.loads((error_dir/'report.json').read_text())['status'],'input_error')

if __name__=='__main__':
    unittest.main()
