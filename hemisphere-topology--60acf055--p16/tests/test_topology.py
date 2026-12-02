"""External oracles use surface constructions, brute force, and input edge directions."""
import itertools
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def audit(faces):
    from surface import analyze
    return analyze(faces)['components'][0]


def strip(twist=False, size=5):
    faces = [[2*i, 2*i+2, 2*i+3, 2*i+1] for i in range(size-1)]
    return faces + [[2*size-2, int(twist), 1-int(twist), 2*size-1]]


def torus(w=5, h=4):
    def at(x, y):
        return (x % w) + w*(y % h)
    return [[at(x,y), at(x+1,y), at(x+1,y+1), at(x,y+1)]
            for y in range(h) for x in range(w)]


def directions(face):
    return list(zip(face, face[1:] + face[:1]))


def no_repeated_direction(faces):
    return max(Counter(pair for f in faces for pair in directions(f)).values()) == 1


def run(*args, stdin=None):
    return subprocess.run([sys.executable, '-B', str(ROOT/'hemisphere.py'), *map(str,args)],
                          cwd=ROOT, input=stdin, text=True, capture_output=True)


class SurfaceTests(unittest.TestCase):
    def test_disk_cylinder_tetra_torus_and_punctured_torus(self):
        tetra = [[0,1,2],[0,3,1],[1,3,2],[0,2,3]]
        for faces, expect in [([[3,1,4,0]],(1,1,0)),(strip(),(0,2,0)),
                              (tetra,(2,0,0)),(torus(),(0,0,1)),(torus()[1:],(-1,1,1))]:
            c = audit(faces)
            self.assertTrue(c['manifold'] and c['orientable'])
            self.assertEqual((c['chi'],len(c['boundary_loops']),c['genus']),expect)
            incidence = Counter(tuple(sorted(e)) for f in faces for e in directions(f))
            traversed = []
            for loop in c['boundary_loops']:
                self.assertEqual(loop[0],loop[-1])
                self.assertEqual(len(loop)-1,len(set(loop)))
                traversed.extend(tuple(sorted(pair)) for pair in zip(loop,loop[1:]))
            self.assertCountEqual(traversed,[e for e,n in incidence.items() if n==1])

    def test_flip_replay_and_mobius_odd_cycle(self):
        for twist in [False,True]:
            faces = strip(twist)
            faces[2] = faces[2][::-1]
            c = audit(faces)
            oracle = any(no_repeated_direction([f[::-1] if bit else f for f, bit in zip(faces, bits)])
                         for bits in itertools.product([0,1],repeat=len(faces)))
            self.assertEqual(c['orientable'],oracle)
            if not twist:
                self.assertTrue(no_repeated_direction([f[::-1] if i in c['flip_faces'] else f
                                                       for i,f in enumerate(faces)]))
            else:
                self.assertTrue(c['manifold'])
                self.assertIsNone(c['genus'])
                self.assertEqual((c['chi'],len(c['boundary_loops'])),(0,1))
                self.check_cycle(c['conflict_cycle'],faces)

    def check_cycle(self,cycle,faces):
        parity = 0
        for i,step in enumerate(cycle):
            self.assertEqual(step['to'],cycle[(i+1)%len(cycle)]['from'])
            a,b = step['edge']
            signs = []
            for fid in [step['from'],step['to']]:
                ev = directions(faces[fid])
                self.assertTrue((a,b) in ev or (b,a) in ev)
                signs.append((a,b) in ev)
            self.assertEqual(step['xor'], int(signs[0]==signs[1]))
            parity ^= step['xor']
        self.assertEqual(parity,1)

    def test_pinches_and_mixed_components(self):
        from surface import analyze
        r = analyze([[0,1,2],[0,3,4],[5,6,7]])
        c,d = r['components']
        self.assertEqual(c['edge_connected_sheets'],[[0],[1]])
        self.assertEqual(c['bad_vertices'][0]['fans'],[[0],[1]])
        self.assertEqual(c['bad_vertices'][0]['vertex'],0)
        self.assertIsNone(c['orientable'])
        self.assertIsNone(c['boundary_loops'])
        self.assertEqual(d['genus'],0)

    def test_edge_incidence_and_cyclic_duplicates(self):
        c = audit([[1,2,0],[0,1,3],[4,1,0]])
        self.assertEqual(c['bad_edges'],[{'edge':[0,1],'faces':[0,1,2]}])
        self.assertEqual([issue['vertex'] for issue in c['bad_vertices']],[0,1])
        self.assertIsNone(c['genus'])
        c = audit([[3,1,2,0],[2,1,3,0]])
        self.assertEqual(c['duplicate_face_groups'],[[0,1]])
        self.assertFalse(c['manifold'])

    def test_parallel_link_arcs(self):
        # Two different faces share the path 0--1--2. Link of 1 is a 2-cycle.
        c = audit([[0,1,2,3],[2,1,0,4]])
        self.assertTrue(c['manifold'])
        self.assertEqual(c['genus'],0)
        self.assertEqual(len(c['boundary_loops'][0]),5)

    def test_vertex_and_face_relabelling_rotation_and_reversal(self):
        rng = random.Random(143)
        for base in [torus(),strip(True)]:
            expected = audit(base)
            for epoch in range(20):
                keys = sorted({v for f in base for v in f})
                vals = keys.copy()
                rng.shuffle(vals)
                mapping = dict(zip(keys,vals))
                faces = []
                for old in base:
                    f = [mapping[v] for v in old]
                    k = rng.randrange(len(f))
                    f = f[k:]+f[:k]
                    faces.append(f[::-1] if rng.randrange(2) else f)
                rng.shuffle(faces)
                c = audit(faces)
                for key in ['manifold','orientable','chi','genus']:
                    self.assertEqual(c[key],expected[key])
                if not c['orientable']:
                    self.check_cycle(c['conflict_cycle'],faces)


class WorkflowTests(unittest.TestCase):
    def test_shipped_inkscape_model(self):
        r = run('examples/szilassi.obj','--json')
        self.assertEqual(r.returncode,0,r.stderr)
        c = json.loads(r.stdout)['components'][0]
        self.assertEqual((c['V'],c['E'],c['F'],c['chi'],c['genus']),(14,21,7,0,1))

    def test_obj_relative_indices_and_locations(self):
        source = ('v 0 0 0\nv 1 0 0\nv 0 1 0\nv 3 3 3\nvt .1\nvn 0 0 1\n'
                  'f -4/1/1 -3//1 -2/1\n')
        r = run('-','--format','obj','--json',stdin=source)
        self.assertEqual(r.returncode,0,r.stderr)
        info = json.loads(r.stdout)
        self.assertEqual(info['face_lines'],[7])
        self.assertEqual(info['unused_vertex_ranges'],[[3,3]])
        self.assertEqual(info['components'][0]['boundary_loops'],[[0,1,2,0]])

    def test_nonmanifold_gate_and_safe_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/'mesh.obj'
            original = (ROOT/'examples/pinched.obj').read_bytes()
            p.write_bytes(original)
            dest = Path(tmp)/'audit.json'
            r = run(p,'--require','manifold','--json','-o',dest)
            self.assertEqual(r.returncode,1,r.stderr)
            self.assertEqual(json.loads(dest.read_text())['components'][0]['genus'],None)
            for blocked in [p,dest]:
                self.assertEqual(run(p,'-o',blocked).returncode,2)
            self.assertEqual(p.read_bytes(),original)

    def test_input_errors(self):
        cases = [('obj','v 0 0 0\nf 1 2 3','line 2'),
                 ('obj','v nan 0 0','line 1'),
                 ('obj','v 0 0 0\nl 1 1','line 2'),
                 ('json','{"faces":[[true,1,2]]}','face 0'),
                 ('json','{"faces":[[0,1,2,0]]}','face 0'),
                 ('json','{"vertex_count":2,"faces":[[0,1,2]]}','face 0')]
        for kind,data,msg in cases:
            r = run('-','--format',kind,stdin=data)
            self.assertEqual(r.returncode,2,r.stderr)
            self.assertIn(msg,r.stderr)
            self.assertNotIn('Traceback',r.stderr)

    def test_sparse_and_empty(self):
        for doc,unused,count,rc in [({'vertex_count':10**12,'faces':[[0,1,10**12-1]]},
                                     [[2,10**12-2]],10**12-3,0),
                                    ({'vertices':[[1,1,1]],'faces':[]},[[0,0]],1,1)]:
            r = run('-','--format','json','--require','orientable','--json',stdin=json.dumps(doc))
            self.assertEqual(r.returncode,rc,r.stderr)
            j = json.loads(r.stdout)
            self.assertEqual(j['unused_vertex_ranges'],unused)
            self.assertEqual(j['unused_vertex_count'],count)
