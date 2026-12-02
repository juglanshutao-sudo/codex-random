"""Known-answer and adversarial V3 checks, separate from the frozen V1 tests."""
from copy import deepcopy
from dataclasses import replace
from fractions import Fraction
import hashlib
import json
import unittest
from wrench_fixture.model import Design
from wrench_fixture.certified import adaptive_domain
from wrench_fixture.replay import verify_domain


def fixture(contacts, name='analytic', moment=0):
    return Design.from_dict({'schema_version':1,'name':name,'units':{'position':'m','force':'N','moment':'N*m'},
        'contacts':contacts,'load_cases':[{'id':'case','wrench':[0,0,moment]}]})


def rehash(report):
    report.pop('report_sha256',None)
    report['report_sha256']=hashlib.sha256(json.dumps(report,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
    return report


class ExactAdaptiveChecks(unittest.TestCase):
    def setUp(self):
        self.jaws=Design.load('examples/opposed_jaws.json')

    def test_exact_diamond_enclosure_and_replay(self):
        report=adaptive_domain(self.jaws,0,tolerance=1e-8,budget=32)
        self.assertEqual(report['status'],'target_met')
        self.assertEqual(Fraction(report['area_inner_exact']),3200)
        self.assertEqual(Fraction(report['area_outer_exact']),3200)
        self.assertTrue(verify_domain(self.jaws,report)['passed'])
        self.assertLessEqual(report['query_count'],32)

    def test_rectangle_has_known_exact_area(self):
        d=fixture([{'id':'x','position':[0,0],'normal':[1,0],'mu':0,'normal_cap':10},
                   {'id':'y','position':[0,0],'normal':[0,1],'mu':0,'normal_cap':20}])
        r=adaptive_domain(d,0,tolerance=0,budget=16)
        self.assertEqual(r['status'],'target_met')
        self.assertEqual(Fraction(r['area_inner_exact']),200)
        self.assertTrue(verify_domain(d,r)['passed'])

    def test_budget_is_not_goal_success(self):
        r=adaptive_domain(self.jaws,0,tolerance=1e-10,budget=1)
        self.assertEqual(r['status'],'budget_exhausted')
        self.assertFalse(r['target_met'])
        self.assertGreater(Fraction(r['hausdorff_squared_upper_exact']),0)
        self.assertTrue(verify_domain(self.jaws,r)['passed'])

    def test_changed_design_rejects_old_report(self):
        r=adaptive_domain(self.jaws,0,tolerance=.01,budget=16)
        changed=self.jaws.edited(caps={'left':39})
        self.assertFalse(verify_domain(changed,r)['passed'])

    def test_tamper_rehashed_support_and_allocation(self):
        r=adaptive_domain(self.jaws,0,tolerance=.01,budget=16)
        bad=deepcopy(r);bad['samples'][0]['support_exact']='0'
        self.assertFalse(verify_domain(self.jaws,rehash(bad))['passed'])
        bad=deepcopy(r);bad['samples'][0]['coefficients_exact'][0]=['999','0']
        self.assertFalse(verify_domain(self.jaws,rehash(bad))['passed'])

    def test_empty_slice_tiny_outside_is_exact(self):
        r=adaptive_domain(self.jaws,2+1e-12,tolerance=.01,budget=8)
        self.assertEqual(r['status'],'empty')
        self.assertEqual(r['query_count'],0)
        self.assertTrue(verify_domain(self.jaws,r)['passed'])

    def test_diagonal_segment_requires_distance_check(self):
        d=fixture([{'id':'diag','position':[0,0],'normal':[1,1],'mu':0,'normal_cap':10}])
        r=adaptive_domain(d,0,tolerance=1e-10,budget=16)
        self.assertEqual(r['dimension_inner'],1)
        self.assertEqual(r['status'],'target_met')
        self.assertEqual(Fraction(r['area_inner_exact']),0)
        self.assertTrue(verify_domain(d,r)['passed'])

    def test_disabled_point_needs_no_lp(self):
        d=self.jaws.edited(disable=['left','right'])
        r=adaptive_domain(d,0,tolerance=0,budget=1)
        self.assertEqual(r['status'],'target_met')
        self.assertEqual(r['dimension_inner'],0)
        self.assertEqual(r['lp_calls'],0)
        self.assertTrue(verify_domain(d,r)['passed'])


class AdaptivePersistenceChecks(unittest.TestCase):
    def test_geometry_edit_is_si_and_roundtrips(self):
        import tempfile
        from pathlib import Path
        d=Design.load('examples/opposed_jaws.json')
        edited=d.edited(positions={'left':[-.06,.003]},normals={'left':[1,.1]},mu={'left':.35},caps={'left':50})
        self.assertEqual(edited.contacts[0].position,(-.06,.003))
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'design.json';edited.save(path)
            self.assertEqual(edited.digest,Design.load(path).digest)

    def test_real_refine_replay_cli_and_wrong_binding(self):
        import tempfile
        from pathlib import Path
        from contextlib import redirect_stdout,redirect_stderr
        from io import StringIO
        from wrench_fixture.cli import main
        with tempfile.TemporaryDirectory() as tmp,redirect_stdout(StringIO()),redirect_stderr(StringIO()):
            out=Path(tmp)/'analysis'
            self.assertEqual(main(['refine','examples/opposed_jaws.json','--case','lift','--out',str(out),'--no-render']),0)
            self.assertEqual(main(['replay',str(out/'design.resolved.json'),str(out/'certificate.json')]),0)
            self.assertEqual(main(['replay','examples/single_contact.json',str(out/'certificate.json')]),4)
            self.assertEqual(main(['refine','examples/opposed_jaws.json','--case','lift','--budget','1','--out',str(out),'--no-render']),3)


if __name__=='__main__':unittest.main()
