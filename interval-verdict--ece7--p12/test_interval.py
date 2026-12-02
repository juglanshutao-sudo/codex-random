"""Independent endpoint-word oracle and CLI regressions."""
import itertools
import unittest

try:
    import algebra
except ImportError:
    algebra = None

# Each group of letters occupies one instant. ab and cd are two intervals.
WORDS = {
    'a b c d': 'before', 'a bc d': 'meets', 'a c b d': 'overlaps',
    'ac b d': 'starts', 'c a b d': 'during', 'c a bd': 'finishes',
    'ac bd': 'equals', 'a c bd': 'finished_by', 'a c d b': 'contains',
    'ac d b': 'started_by', 'c a d b': 'overlapped_by', 'c ad b': 'met_by',
    'c d a b': 'after',
}

def oracle(a, b):
    ends = a + b
    word = ' '.join(''.join(c for c, value in zip('abcd', ends) if value == rank)
                    for rank in sorted(set(ends)))
    return WORDS[word]

class AlgebraTest(unittest.TestCase):
    def test_all_compositions_and_inverses(self):
        self.assertIsNotNone(algebra, 'algebra module required')
        points = list(itertools.combinations(range(6), 2))
        expected = {}
        for a, b, c in itertools.product(points, repeat=3):
            x, y = oracle(a, b), oracle(b, c)
            expected.setdefault((x, y), set()).add(oracle(a, c))
        self.assertEqual(len(expected), 169)
        for (x, y), values in expected.items():
            self.assertEqual(algebra.compose(frozenset([x]), frozenset([y])), values)
        for a,b in itertools.product(points, repeat=2):
            self.assertEqual(algebra.INVERSE[oracle(a,b)], oracle(b,a))

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def network(names, rows):
    return {'intervals': names, 'constraints': [
        {'id': f'c{i}', 'left': a, 'right': b, 'allow': rel}
        for i, (a, b, rel) in enumerate(rows)]}

def cli(data, *options):
    return subprocess.run([sys.executable, str(ROOT/'verdict.py'), '-', *options],
                          input=json.dumps(data), text=True, capture_output=True)

class WorkflowTest(unittest.TestCase):
    def test_witness_and_local_closure(self):
        data = network(['X','Y','Z'], [('X','Y',['meets']), ('Y','Z',['meets'])])
        local = cli(data, '--propagate-only')
        self.assertEqual(local.returncode, 0, local.stderr)
        out = json.loads(local.stdout)
        self.assertEqual(out['global'], 'not_checked')
        self.assertIn({'left':'X','right':'Z','allow':['before']}, out['pairs'])
        out = json.loads(cli(data).stdout)
        self.assertEqual(out['global'], 'satisfiable')
        w = {k:tuple(v) for k,v in out['witness'].items()}
        for row in data['constraints']:
            self.assertIn(oracle(w[row['left']],w[row['right']]), row['allow'])

    def test_input_and_composition_conflicts(self):
        rows=[('X','Y',['meets']), ('Y','Z',['meets']), ('X','Z',['overlaps'])]
        for data in [network(['X','Y','Z'], rows),
                     network(['X','Y'], [('Y','X',['after']),('X','Y',['after'])]),
                     network(['X'], [('X','X',['before'])]),
                     network(['X','Y'], [('X','Y',[])])]:
            with self.subTest(data=data):
                result=cli(data)
                self.assertEqual(result.returncode, 1, result.stderr)
                out=json.loads(result.stdout)
                self.assertEqual(out['global'], 'unsatisfiable')
                self.assertEqual(out['local'], 'inconsistent')
                self.assertEqual(out['trace'][-1]['after'],[])
                self.assertTrue(out['trace'][-1]['sources'])

    def test_unknown_is_distinct_and_empty_has_witness(self):
        out=cli(network(['a','b'], [('a','b',['before','meets'])]), '--budget','0')
        self.assertEqual(out.returncode, 3, out.stderr)
        self.assertEqual(json.loads(out.stdout)['global'],'unknown')
        empty=json.loads(cli(network([],[])).stdout)
        self.assertEqual(empty['witness'], {})

    def test_invalid_edges_and_ids_report_input_error(self):
        cases=[network(['x'], [('x','z',['before'])]), network(['x'], [('x','x',['bad'])]),
               network(['x','x'],[]), network(['x'], [('x','x','equals')])]
        dup=network(['x'], [('x','x',['equals'])]*2)
        dup['constraints'][1]['id']='c0'
        for data in cases+[dup]:
            result=cli(data)
            self.assertEqual(result.returncode, 2)
            self.assertNotIn('Traceback',result.stderr)
            self.assertIn('input:',result.stderr)

class ExactTest(unittest.TestCase):
    def test_pc_trap_against_finite_endpoint_enumeration(self):
        data = json.loads((ROOT / 'examples/pc-trap.json').read_text())
        out = json.loads(cli(data).stdout)
        self.assertEqual((out['local'], out['global']), ('path_consistent','unsatisfiable'))
        # A realization on a line compresses to at most eight endpoint ranks.
        points = list(itertools.combinations(range(8), 2))
        names = data['intervals']
        edges = [(names.index(row['left']), names.index(row['right']), set(row['allow']))
                 for row in data['constraints']]
        permitted = [{(i,j) for i,a in enumerate(points) for j,b in enumerate(points)
                      if oracle(a,b) in allow} for _,_,allow in edges]
        models = sum(all((assignment[a],assignment[b]) in valid
                         for (a,b,_),valid in zip(edges,permitted))
                     for assignment in itertools.product(range(len(points)), repeat=4))
        self.assertEqual(models, 0)
        # Search report splits every surviving atom; a partial search has no proof.
        proof = out['proof']['tree']
        for i, node in enumerate(proof):
            children = [step['choice'] for step in proof if step['parent'] == i]
            if 'split' in node:
                a,b = node['split']
                domain = next(row['allow'] for row in out['pairs']
                              if row['left'] == names[a] and row['right'] == names[b])
                self.assertCountEqual(children, [[a,b,r] for r in domain])
            else:
                self.assertEqual(children, [])
                self.assertEqual(node['outcome'], 'strict_cycle')
        budget = out['visited']
        self.assertEqual(cli(data,'--budget',str(budget)).returncode, 1)
        partial = json.loads(cli(data,'--budget',str(budget-1)).stdout)
        self.assertEqual(partial['global'],'unknown')
        self.assertNotIn('proof',partial)

    def test_generated_disjunctions_against_three_interval_oracle(self):
        import random
        from network import closure, validate
        from model import search
        rng = random.Random(1326)
        points = list(itertools.combinations(range(6), 2))
        scenarios = {(oracle(a,b),oracle(a,c),oracle(b,c))
                     for a,b,c in itertools.product(points,repeat=3)}
        for _ in range(120):
            rows = [(a,b,rng.sample(list(WORDS.values()),rng.randint(1,4)))
                    for a,b in itertools.combinations('ABC',2)]
            names, constraints = validate(network(list('ABC'),rows))
            actual = {s for s in scenarios if all(r in row[2] for r,row in zip(s,rows))}
            mat, _, local_ok = closure(names,constraints)
            answer = search(names,constraints,mat,1000) if local_ok else {'global':'unsatisfiable'}
            expected = 'satisfiable' if actual else 'unsatisfiable'
            self.assertEqual(answer['global'], expected, rows)
            if actual:
                for i,(a,b) in enumerate(itertools.combinations(range(3),2)):
                    self.assertTrue({s[i] for s in actual} <= mat[a][b])
                w = [tuple(answer['witness'][n]) for n in names]
                self.assertIn((oracle(w[0],w[1]),oracle(w[0],w[2]),oracle(w[1],w[2])),actual)

    def test_saved_and_tampered_witnesses(self):
        from tempfile import TemporaryDirectory
        data = json.loads((ROOT/'examples/broadcast.json').read_text())
        report = json.loads(cli(data).stdout)
        with TemporaryDirectory() as temp:
            path = Path(temp)/'witness.json'
            path.write_text(json.dumps(report))
            result = cli(data,'--check-witness',str(path))
            self.assertEqual(json.loads(result.stdout), {'valid':True,'checked':3,'violations':[]})
            report['witness']['采集'] = [50,51]
            path.write_text(json.dumps(report))
            result = cli(data,'--check-witness',str(path))
            self.assertEqual(result.returncode,1)
            self.assertIn({'id':'handoff','actual':'after'},json.loads(result.stdout)['violations'])
            report['witness']['采集'] = [0,0]
            path.write_text(json.dumps(report))
            self.assertEqual(cli(data,'--check-witness',str(path)).returncode,2)
