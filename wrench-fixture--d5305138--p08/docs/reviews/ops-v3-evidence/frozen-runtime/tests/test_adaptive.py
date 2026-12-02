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


class AdaptiveAdversarialChecks(unittest.TestCase):
    def setUp(self):
        self.jaws=Design.load('examples/opposed_jaws.json')

    def test_independent_product_edge_oracle_across_nonzero_slices(self):
        from v3.oracle import slice_vertices,directed_distance2
        for mu,cap,moment in [(.1,20,.08),(.3,50,.6),(.7,35,-.8),(.5,40,.8)]:
            d=self.jaws.edited(mu={'left':mu,'right':mu},caps={'left':cap,'right':cap})
            r=adaptive_domain(d,moment,tolerance=1e-9,budget=32)
            oracle=slice_vertices(d.to_dict(),moment)['vertices']
            inner=[tuple(map(Fraction,p)) for p in r['inner_vertices_exact']]
            outer=[tuple(map(Fraction,p)) for p in r['outer_vertices_exact']]
            self.assertEqual(directed_distance2(inner,oracle),0)
            self.assertEqual(directed_distance2(oracle,outer),0)
            self.assertTrue(verify_domain(d,r)['passed'])

    def test_bad_scaling_still_has_exact_support_evidence(self):
        from v3.oracle import slice_vertices,directed_distance2
        d=self.jaws.edited(positions={'left':[-1e-12,0],'right':[1e-12,0]},
                          mu={'left':1e-10,'right':1e-10},caps={'left':1e12,'right':1e12})
        r=adaptive_domain(d,7e-11,tolerance=.01,budget=32)
        oracle=slice_vertices(d.to_dict(),7e-11)['vertices']
        self.assertTrue(verify_domain(d,r)['passed'])
        self.assertEqual(directed_distance2([tuple(map(Fraction,p)) for p in r['inner_vertices_exact']],oracle),0)
        self.assertEqual(directed_distance2(oracle,[tuple(map(Fraction,p)) for p in r['outer_vertices_exact']]),0)

    def test_lp_runtime_failure_uses_proven_exact_fallback(self):
        from unittest.mock import patch
        with patch('wrench_fixture.certified.linprog',side_effect=RuntimeError('deliberate failure injection')):
            r=adaptive_domain(self.jaws,0,tolerance=.01,budget=16)
        self.assertEqual(r['status'],'target_met')
        self.assertEqual(r['lp_nonoptimal_calls'],r['lp_calls'])
        self.assertTrue(verify_domain(self.jaws,r)['passed'])

    def test_exact_endpoint_is_a_point(self):
        d=self.jaws.edited(positions={'left':[-.125,0],'right':[.125,0]})
        r=adaptive_domain(d,5,tolerance=0,budget=16)
        self.assertEqual(r['status'],'target_met')
        self.assertEqual(r['dimension_inner'],0)
        self.assertTrue(verify_domain(d,r)['passed'])

    def test_translated_coordinate_frame_preserves_exact_slice(self):
        d=self.jaws.edited(positions={'left':[-.125,0],'right':[.125,0]})
        r=adaptive_domain(d,.5,tolerance=0,budget=24)
        data=d.to_dict();data['reference_origin']=[.5,-.25]
        for c in data['contacts']:c['position']=[c['position'][0]+.5,c['position'][1]-.25]
        shifted=Design.from_dict(data);other=adaptive_domain(shifted,.5,tolerance=0,budget=24)
        self.assertEqual(r['inner_vertices_exact'],other['inner_vertices_exact'])
        self.assertFalse(verify_domain(shifted,r)['passed'])

    def test_origin_change_requires_moment_shear(self):
        from v3.oracle import point_distance2,slice_vertices
        d=self.jaws.edited(positions={'left':[-.125,0],'right':[.125,0]})
        data=d.to_dict();data['reference_origin']=[.125,0];shifted=Design.from_dict(data)
        point=(Fraction(0),Fraction(-20))
        self.assertEqual(point_distance2(point,slice_vertices(d.to_dict(),1)['vertices']),0)
        self.assertEqual(point_distance2(point,slice_vertices(shifted.to_dict(),3.5)['vertices']),0)
        r=adaptive_domain(shifted,3.5,tolerance=1e-8,budget=24)
        self.assertTrue(verify_domain(shifted,r)['passed'])

    def test_rotation_matches_independent_geometry(self):
        import math
        from v3.oracle import slice_vertices,directed_distance2
        a=.47;cs,sn=math.cos(a),math.sin(a);data=self.jaws.to_dict()
        for c in data['contacts']:
            for key in ['position','normal']:
                x,y=c[key];c[key]=[cs*x-sn*y,sn*x+cs*y]
        d=Design.from_dict(data);r=adaptive_domain(d,0,tolerance=1e-8,budget=32)
        truth=slice_vertices(d.to_dict(),0)['vertices']
        self.assertEqual(directed_distance2([tuple(map(Fraction,p)) for p in r['inner_vertices_exact']],truth),0)
        self.assertTrue(verify_domain(d,r)['passed'])

    def test_rehashed_polygon_history_and_count_tampering_rejected(self):
        r=adaptive_domain(self.jaws,0,tolerance=.01,budget=16)
        bad=deepcopy(r);bad['outer_vertices_exact'][0][0]='999'
        self.assertFalse(verify_domain(self.jaws,rehash(bad))['passed'])
        bad=deepcopy(r);bad['trace'][0]['area_outer_exact']='1'
        self.assertFalse(verify_domain(self.jaws,rehash(bad))['passed'])
        bad=deepcopy(r);bad['query_count']+=1
        self.assertFalse(verify_domain(self.jaws,rehash(bad))['passed'])

    def test_rehashed_lp_residual_and_target_tampering_rejected(self):
        r=adaptive_domain(self.jaws,0,tolerance=.01,budget=1)
        bad=deepcopy(r);bad['samples'][0]['lp']['moment_residual_exact']='1'
        self.assertFalse(verify_domain(self.jaws,rehash(bad))['passed'])
        bad=deepcopy(r);bad['target_met']=True;bad['status']='target_met'
        self.assertFalse(verify_domain(self.jaws,rehash(bad))['passed'])
        bad=deepcopy(r);bad['external_moment_nm']=.5;bad['contact_moment_exact']='-1/2'
        self.assertFalse(verify_domain(self.jaws,rehash(bad))['passed'])

    def test_invalid_budget_tolerance_and_geometry_are_rejected(self):
        from wrench_fixture.model import DesignError
        for budget in [0,129,True,1.5]:
            with self.assertRaises(DesignError):adaptive_domain(self.jaws,budget=budget)
        for tolerance in [-1,float('nan'),True]:
            with self.assertRaises(DesignError):adaptive_domain(self.jaws,tolerance=tolerance)
        with self.assertRaises(DesignError):self.jaws.edited(normals={'left':[0,0]})
        with self.assertRaises(DesignError):self.jaws.edited(positions={'unknown':[0,0]})
        self.assertFalse(verify_domain(self.jaws,None)['passed'])

    def test_report_roundtrip_exact_and_replay_has_no_numeric_imports(self):
        import subprocess,sys,tempfile
        from pathlib import Path
        r=adaptive_domain(self.jaws,0,tolerance=.01,budget=16)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'certificate.json';p.write_text(json.dumps(r));self.assertEqual(json.loads(p.read_text()),r)
            code="""import sys
class Block:
 def find_spec(self,name,*args):
  if name.split('.')[0] in {'numpy','scipy','matplotlib'}:raise RuntimeError('forbidden numeric dependency '+name)
sys.meta_path.insert(0,Block())
from wrench_fixture.replay import main
raise SystemExit(main(sys.argv[1:]))
"""
            result=subprocess.run([sys.executable,'-c',code,'examples/opposed_jaws.json',str(p)],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)


if __name__=='__main__':unittest.main()
