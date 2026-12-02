import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from interlock_forge.model import load_recipe,make_recipe,revised,validate_recipe,write_json
from interlock_forge.solver import analyse,solve
from interlock_forge.validator import validate_trace
from interlock_forge.mesh import piece_mesh,audit_mesh,read_stl
from interlock_forge.exporter import export_bundle
from tests.occupancy_oracle import first_release

ROOT=Path(__file__).resolve().parents[1]
SLUGS=('apprentice','paired-slide','changed-key')
def recipe(slug='paired-slide'):return load_recipe(ROOT/'examples'/f'{slug}.json')
def solution(slug='paired-slide'):return json.loads((ROOT/'examples'/f'{slug}.solution.json').read_text())

class MotionTests(unittest.TestCase):
    def test_all_studies_solve_and_reverse(self):
        for slug in SLUGS:
            with self.subTest(slug=slug):
                r=recipe(slug);s=analyse(r);v=validate_trace(r,s)
                self.assertEqual(s['status'],'solved');self.assertTrue(s['targets_met']);self.assertTrue(v['valid'],v);self.assertTrue(v['reassembly_exact'])
    def test_group_motion_is_necessary(self):
        r=recipe();s=solution();self.assertEqual(s['initial_single_moves'],0);self.assertEqual(s['metrics']['group_preparations'],1)
        oracle=first_release(r,'A',max_group=1);self.assertEqual(oracle['states'],1);self.assertTrue(oracle['exhausted']);self.assertIsNone(oracle['level'])
    def test_independent_first_release_levels(self):
        for slug,key,level in (('apprentice','A',1),('paired-slide','A',2),('paired-slide','B',3),('changed-key','B',3)):
            with self.subTest(slug=slug,key=key):
                r=recipe(slug);r=revised(r,lambda v:v['goals'].update(first_key=key),'test key selection');self.assertEqual(first_release(r,key)['level'],level)
                actual=analyse(r);self.assertEqual(actual['first_release']['minimum_level'],level);self.assertTrue(actual['first_release']['minimum_proven'])
    def test_recursive_prefix_is_distinct_from_level(self):
        self.assertEqual(solution('apprentice')['metrics']['recursive_prefix_depth'],1);self.assertEqual(solution()['metrics']['recursive_prefix_depth'],0)
    def test_strict_recursive_target_changes_search(self):
        r=revised(recipe(),lambda v:v['goals'].update(recursive_depth=1),'strict objective');self.assertEqual(solve(r)['status'],'unknown')
    def test_validator_rejects_false_recursive_claim_on_loose_slabs(self):
        r=make_recipe({'A':[(0,0,0)],'B':[(2,0,0)],'C':[(4,0,0)]});s=solve(r)
        r=revised(r,lambda v:v['goals'].update(recursive_depth=1),'strict objective');s['recipe_hash']=r['fingerprint'];v=validate_trace(r,s)
        self.assertFalse(v['valid']);self.assertIn('recursive',' '.join(v['errors']))
    def test_minimum_target_cannot_be_satisfied_by_padding(self):
        r=revised(recipe('apprentice'),lambda v:v['goals'].update(min_first_level=4),'too ambitious');s=analyse(r)
        self.assertEqual(s['status'],'solved');self.assertEqual(s['first_release']['minimum_level'],1);self.assertFalse(s['targets_met'])
    def test_exhausted_bounds_are_unknown(self):
        for limits in ({'max_nodes':0},{'max_nodes':1},{'radius':0},{'max_depth':1},{'max_group':1}):
            with self.subTest(limits=limits):self.assertEqual(solve(recipe(),**limits)['status'],'unknown')
    def test_discovered_state_budget_is_a_hard_limit(self):
        s=solve(recipe(),max_states=1);self.assertEqual(s['status'],'unknown');self.assertEqual(s['reason'],'state_budget');self.assertEqual(s['discovered'],1)
    def test_tampered_group_collides(self):
        s=solution();s['moves'][0]['pieces']=['A'];v=validate_trace(recipe(),s);self.assertFalse(v['valid']);self.assertIn('collision',' '.join(v['errors']))
    def test_incomplete_trace_is_rejected(self):
        s=solution();s['moves'].pop();self.assertFalse(validate_trace(recipe(),s)['valid'])
    def test_stale_trace_after_tolerance_edit(self):
        r=revised(recipe(),lambda v:v['manufacturing'].update(inset_mm=.16),'tolerance change');v=validate_trace(r,solution());self.assertFalse(v['valid']);self.assertIn('fingerprint',' '.join(v['errors']))
    def test_first_key_order_is_independently_enforced(self):
        r=revised(recipe(),lambda v:v['goals'].update(first_key='B'),'different key');s=solution();s['recipe_hash']=r['fingerprint'];v=validate_trace(r,s);self.assertFalse(v['valid']);self.assertIn('required key/order',' '.join(v['errors']))
    def test_remove_requires_separating_plane(self):
        r=make_recipe({'A':[(0,0,0)],'B':[(2,2,0)]});s={'recipe_hash':r['fingerprint'],'moves':[{'kind':'remove','pieces':['A'],'axis':'x','distance':1}]};v=validate_trace(r,s)
        self.assertFalse(v['valid']);self.assertIn('separating plane',' '.join(v['errors']))
    def test_malformed_trace_is_a_clean_failure(self):
        cases=[{'recipe_hash':recipe()['fingerprint'],'moves':None}]
        for field,value in (('pieces',[['A']]),('distance',True)):
            s=solution();s['moves'][0][field]=value;cases.append(s)
        for s in cases:self.assertFalse(validate_trace(recipe(),s)['valid'])

class FabricationTests(unittest.TestCase):
    def test_l_shape_erosion_known_volume(self):
        v,f=piece_mesh([(0,0,0),(1,0,0),(0,1,0)],10,.2);a=audit_mesh(v,f)
        self.assertTrue(a['watertight']);self.assertEqual(a['surface_components'],1);self.assertAlmostEqual(a['volume_mm3'],(3*100-8*10*.2+4*.2**2)*9.6,places=5)
    def test_open_and_disconnected_meshes_are_detected(self):
        v,f=piece_mesh([(0,0,0)],10,.2);self.assertFalse(audit_mesh(v,f[:-1])['watertight'])
        v2=[(x+30,y,z) for x,y,z in v];f2=[tuple(i+len(v) for i in t) for t in f];a=audit_mesh(v+v2,f+f2)
        self.assertTrue(a['watertight']);self.assertEqual(a['surface_components'],2)
    def test_eleven_manufactured_parts_roundtrip(self):
        count=0
        with tempfile.TemporaryDirectory(dir=ROOT/'evidence') as tmp:
            for slug in SLUGS:
                out=Path(tmp)/slug;manifest=export_bundle(recipe(slug),solution(slug),out)
                for part in manifest['parts']:
                    a=audit_mesh(*read_stl(out/part['stl']));self.assertTrue(a['watertight']);self.assertEqual(a['surface_components'],1);self.assertGreater(a['volume_mm3'],0);count+=1
        self.assertEqual(count,11)
    def test_pair_clearance_is_twice_inset(self):
        a=audit_mesh(*piece_mesh([(0,0,0)],10,.2));b=audit_mesh(*piece_mesh([(1,0,0)],10,.2));self.assertAlmostEqual(b['bounds_mm'][0][0]-a['bounds_mm'][1][0],.4)

class AuthoringTests(unittest.TestCase):
    def test_face_connectivity_and_disjointness(self):
        for parts in ({'A':[(0,0,0),(1,1,0)],'B':[(3,0,0)]},{'A':[(0,0,0)],'B':[(0,0,0)]}):
            with self.assertRaises(ValueError):make_recipe(parts)
    def test_external_mutation_requires_import(self):
        r=recipe();r['manufacturing']['inset_mm']=.2
        with self.assertRaisesRegex(ValueError,'fingerprint'):validate_recipe(r)
    def test_complete_command_line_authoring_loop(self):
        def cli(*args,expected=0):
            run=subprocess.run([sys.executable,'-m','interlock_forge',*map(str,args)],cwd=ROOT,text=True,capture_output=True)
            self.assertEqual(run.returncode,expected,run.stdout+run.stderr);return run
        with tempfile.TemporaryDirectory(dir=ROOT/'evidence') as tmp:
            d=Path(tmp);r=d/'work.json';s=d/'work.solution.json';branch=d/'branch.json';bsolve=d/'branch.solution.json'
            cli('init',r);cli('solve',r,'-o',s);cli('validate',r,s);before=r.read_bytes()
            cli('edit',r,'--add','A','63,63,63',expected=2);self.assertEqual(r.read_bytes(),before)
            cli('revise',r,branch,'--first-key','B','--min-level','3');cli('edit',branch,'--transfer','0,0,0','D','C');cli('validate',branch,s,expected=1)
            cli('solve',branch,'-o',bsolve);cli('compare',r,branch,'-o',d/'comparison.json');cli('export',branch,'--solution',bsolve,'--out-dir',d/'parts')
            reopened=load_recipe(branch);self.assertEqual(reopened['revision'],3);self.assertEqual(reopened['goals']['first_key'],'B');self.assertNotIn('analysis',reopened['history'][-1]);cli('mesh-check',d/'parts'/'A.stl')

if __name__=='__main__':unittest.main()
