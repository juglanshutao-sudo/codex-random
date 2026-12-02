import copy
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def check(name, report):
    return subprocess.run([sys.executable, '-B', str(ROOT/'check_proof.py'),
                           str(ROOT/'examples'/f'{name}.json'), '-'],
                          input=json.dumps(report), text=True, capture_output=True)


def read(name):
    return json.loads((ROOT/'evidence'/f'{name}.json').read_text())


class CertificateTest(unittest.TestCase):
    def test_both_negative_reports(self):
        for name, expected in [('conflict', 0), ('pc-trap', 19)]:
            result = check(name, read(name))
            self.assertEqual(result.returncode, 0, result.stderr)
            out = json.loads(result.stdout)
            self.assertTrue(out['valid'])
            self.assertEqual(out['contradictory_leaves'], expected)

    def test_tampering_and_budget_are_rejected(self):
        original = read('pc-trap')
        mutations = []
        def change(name, mutator):
            data = copy.deepcopy(original)
            mutator(data)
            mutations.append((name, 'pc-trap', data))
        def drop_child(d):
            d['proof']['tree'].pop()
            d['visited'] -= 1
        change('missing child', drop_child)
        change('fake root cycle',lambda d:d.update(visited=1,proof=dict(d['proof'],tree=[
            {'parent':None,'choice':None,'outcome':'strict_cycle'}])))
        change('untrusted domain',lambda d:d['pairs'][0]['allow'].pop())
        change('fabricated fixed atom',lambda d:d['proof']['fixed'].append([0,1,'equals']))
        change('bad parent type',lambda d:d['proof']['tree'][1].update(parent=False))
        change('duplicated branch',lambda d:d['proof']['tree'][1]['choice'].__setitem__(2,'started_by'))
        change('false trace premise',lambda d:d['trace'][0]['candidate'].clear())
        change('pending budget search',lambda d:d.update(**{'global':'unknown','reason':'node_budget','pending':1}))
        change('unexpected pending nodes',lambda d:d.update(pending=1))
        local = read('conflict')
        local['trace'][-1]['sources'].pop()
        mutations.append(('false local attribution','conflict',local))
        for desc, name, data in mutations:
            with self.subTest(desc=desc):
                result = check(name,data)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertFalse(json.loads(result.stdout)['valid'])

    def test_stale_certificate_and_non_negative_conclusions(self):
        network = json.loads((ROOT/'examples/pc-trap.json').read_text())
        network['constraints'].pop()
        result = subprocess.run([sys.executable, '-B', str(ROOT/'check_proof.py'), '-',
                                 str(ROOT/'evidence/pc-trap.json')], input=json.dumps(network),
                                text=True,capture_output=True)
        self.assertEqual(result.returncode,1)
        for status in ['satisfiable','not_checked','unknown']:
            result=check('pc-trap', {'global':status})
            self.assertEqual(result.returncode,1)
            self.assertFalse(json.loads(result.stdout)['valid'])

    def test_derived_domains_and_nonempty_fixed_set(self):
        import tempfile
        data = json.loads((ROOT/'examples/pc-trap.json').read_text())
        data['intervals'].append('E')
        data['constraints'].append({'id':'tie','left':'E','right':'A','allow':['equals']})
        with tempfile.TemporaryDirectory() as directory:
            network = Path(directory)/'tied.json'
            network.write_text(json.dumps(data))
            run = subprocess.run([sys.executable,'-B',str(ROOT/'verdict.py'),str(network)],
                                 capture_output=True,text=True)
            report = json.loads(run.stdout)
            self.assertEqual(run.returncode, 1)
            self.assertTrue(report['proof']['fixed'])
            self.assertTrue(any('via' in s for s in report['trace']))
            def verify(case):
                return subprocess.run([sys.executable,'-B',str(ROOT/'check_proof.py'),str(network),'-'],
                                      input=json.dumps(case),capture_output=True,text=True)
            self.assertEqual(verify(report).returncode, 0)
            revised = copy.deepcopy(report)
            revised['proof']['fixed'].clear()
            self.assertEqual(verify(revised).returncode, 1)
            next(s for s in report['trace'] if 'via' in s)['left_premise'] = []
            self.assertEqual(verify(report).returncode, 1)

    def test_independent_leaf_check_against_endpoint_assignments(self):
        import itertools
        from check_proof import strict_cycle
        from test_interval import oracle
        points = list(itertools.combinations(range(6), 2))
        scenarios = {(oracle(a,b),oracle(a,c),oracle(b,c))
                     for a,b,c in itertools.product(points, repeat=3)}
        relations = sorted({s[0] for s in scenarios})
        pairs = [(0,1),(0,2),(1,2)]
        for atoms in itertools.product(relations,repeat=3):
            choices = [(a,b,r) for (a,b),r in zip(pairs,atoms)]
            self.assertEqual(strict_cycle(3,choices), atoms not in scenarios, atoms)
