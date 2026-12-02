"""Public verifier tests mutate otherwise genuine reports and the source mesh."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CLI = str(ROOT/'hemisphere.py')


class Verification(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)

    def issue(self, mesh):
        self.mesh = self.work/'mesh.json'
        self.mesh.write_text(json.dumps(mesh))
        p = subprocess.run([sys.executable,'-B',CLI,str(self.mesh),'--json'],
                           capture_output=True,text=True,check=True)
        return json.loads(p.stdout)

    def check(self, report, status):
        proof = self.work/'report.json'
        proof.write_text(json.dumps(report))
        p = subprocess.run([sys.executable,'-B',CLI,str(self.mesh),'--verify',str(proof)],
                           capture_output=True,text=True)
        self.assertEqual(p.returncode,status,(p.stdout,p.stderr))
        self.assertNotIn('Traceback',p.stderr)
        if status == 0:
            self.assertIn('Verified',p.stdout)
        else:
            self.assertIn('certificate',p.stderr)

    def test_support_sheet_and_fan_forgery(self):
        r = self.issue([[0,1,2],[0,3,4],[5,6,7]])
        self.check(r,0)
        for key, value in [('face_ids',[0]),('chi',8),('edge_connected_sheets',[[0,1]]),
                           ('bad_vertices',[]),('genus',0),('boundary_loops',[]),('V',True)]:
            forged = copy.deepcopy(r)
            forged['components'][0][key] = value
            self.check(forged,1)
        forged = copy.deepcopy(r)
        forged['components'].pop()
        self.check(forged,1)

    def test_orientation_and_boundary_proofs(self):
        r = self.issue([[0,1,2],[2,0,3]])
        self.check(r,0)
        c = r['components'][0]
        saved = c['flip_faces']
        c['flip_faces'] = []
        self.check(r,1)
        c['flip_faces'] = sorted({0,1} - set(saved))
        c['boundary_loops'][0].reverse()
        self.check(r,0)  # alternative global orientation and boundary direction
        c['boundary_loops'][0] = c['boundary_loops'][0][:-1]
        self.check(r,1)

    def test_mobius_odd_cycle_and_source_mismatch(self):
        doc = json.loads((ROOT/'examples/mobius.json').read_text())
        r = self.issue(doc)
        self.check(r,0)
        cycle = r['components'][0]['conflict_cycle']
        for k,v in [('edge',[0,9]),('from',True),('to',127),('xor',2)]:
            bad = copy.deepcopy(r)
            bad['components'][0]['conflict_cycle'][0][k] = v
            self.check(bad,1)
        cycle.append(copy.deepcopy(cycle[-1]))
        self.check(r,1)
        cycle.pop()
        doc['faces'][-1] = [8,0,1,9]  # remove the twist
        self.mesh.write_text(json.dumps(doc))
        self.check(r,1)

    def test_duplicate_branch_and_sparse_mismatches(self):
        r = self.issue({'vertex_count':10**10, 'faces':[[0,1,2],[2,1,0],[1,2,4]]})
        self.check(r,0)
        for key,val in [('duplicate_face_groups',[]),('bad_edges',[]),('boundary_edges',[])]:
            bad = copy.deepcopy(r)
            bad['components'][0][key] = val
            self.check(bad,1)
        r['unused_vertex_ranges'] = []
        self.check(r,1)

    def test_does_not_invoke_analyzer(self):
        import io
        from unittest.mock import patch
        sys.path.insert(0,str(ROOT))
        import hemisphere
        try:
            report = self.issue([[0,1,2]])
            p = self.work/'report.json'
            p.write_text(json.dumps(report))
            with patch.object(hemisphere,'analyze',side_effect=AssertionError('analyzer called')):
                with patch('sys.stdout',new_callable=io.StringIO):
                    self.assertEqual(hemisphere.main([str(self.mesh),'--verify',str(p)]),0)
        finally:
            sys.path.remove(str(ROOT))
