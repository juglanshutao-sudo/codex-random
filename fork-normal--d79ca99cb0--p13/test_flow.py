import copy
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from contextlib import redirect_stdout, redirect_stderr
import unittest
from fork_normal import analyze, main
from proof import replay
from terms import read_rules

EXAMPLES = Path(__file__).parent / 'examples'


def load(name):
    return read_rules((EXAMPLES / f'{name}.trs').read_text())


class Flow(unittest.TestCase):
    def test_join_and_unknown_limits(self):
        rules = load('optimizer')
        for d, s, verdict in [(0, 8, 'unknown'), (1, 8, 'unknown'), (2, 2, 'unknown'),
                              (2, 3, 'locally-confluent')]:
            with self.subTest(depth=d, states=s):
                c = analyze(rules, d, s)
                self.assertEqual(replay(rules, c), verdict)
        self.assertEqual([x['rule'] for x in c['forks'][0]['result']['paths'][1]], ['emit', 'lower'])

    def test_different_irreducibles(self):
        rules = load('counterexample')
        self.assertEqual(replay(rules, analyze(rules, 1, 2)), 'nonconfluent')
        self.assertEqual(replay(rules, analyze(rules, 0, 1)), 'unknown')

    def test_once_each_overlap(self):
        rules = read_rules('r: f(f(?x)) -> a\ns: f(a) -> b')
        c = analyze(rules, 3, 12)
        self.assertCountEqual([(e['overlap']['outer'],e['overlap']['inner'],e['overlap']['position'])
                               for e in c['forks']], [('r','r',[1]), ('r','s',[1])])
        self.assertEqual(replay(rules, c), c['verdict'])

    def test_cyclic_locally_confluent(self):
        rules = load('local-only')
        c = analyze(rules, 3, 10)
        self.assertEqual(len(c['forks']), 2)
        self.assertEqual(replay(rules, c), 'locally-confluent')

    def test_open_variable_witness_and_no_overlap(self):
        for name, expected, n in [('separation', 'nonconfluent', 1),
                                  ('occurs', 'locally-confluent', 0)]:
            rules = load(name)
            c = analyze(rules, 3, 5)
            self.assertEqual(n, len(c['forks']))
            self.assertEqual(replay(rules, c), expected)

    def test_tamper(self):
        rules = load('optimizer')
        for field in ('hash', 'coverage', 'false-pos', 'rule', 'end', 'verdict', 'mgu',
                      'not-normal', 'false-join'):
            c = copy.deepcopy(analyze(rules, 4, 100))
            fork = c['forks'][0]
            if field == 'hash':
                c['rules_sha256'] = ''
            elif field == 'coverage':
                c['forks'] = []
            elif field == 'false-pos':
                fork['overlap']['position'] = [True]
            elif field == 'rule':
                fork['result']['paths'][1][0]['rule'] = 'lower'
            elif field == 'end':
                fork['result']['paths'][1][1]['result'] = 'bad'
            elif field == 'verdict':
                c['verdict'] = 'confluent'
            elif field == 'mgu':
                fork['overlap']['mgu'] = {'?X': 'a'}
            elif field == 'not-normal':
                fork['result'] = dict(status='distinct-normal-forms', paths=[[], []])
                c['verdict'] = 'nonconfluent'
            elif field == 'false-join':
                fork['result']['paths'][1] = []
            with self.subTest(field=field), self.assertRaises(ValueError):
                replay(rules, c)

    def test_persist_and_errors(self):
        with TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            rules = Path(tmp, 'x.trs')
            proof = Path(tmp, 'proof.json')
            data = (EXAMPLES / 'optimizer.trs').read_bytes()
            rules.write_bytes(data)
            self.assertEqual(main(['analyze', str(rules), '--proof', str(proof)]), 0)
            self.assertEqual(main(['verify', str(rules), str(proof)]), 0)
            old = proof.read_bytes()
            self.assertEqual(main(['analyze', str(rules), '--proof', str(rules)]), 2)
            self.assertEqual(rules.read_bytes(), data)
            rules.write_text('broken')
            self.assertEqual(main(['analyze', str(rules), '--proof', str(proof)]), 2)
            self.assertEqual(proof.read_bytes(), old)
            rules.write_bytes(data)
            self.assertEqual(main(['analyze', str(rules), '--proof', str(Path(tmp,'no','proof'))]), 2)
            proof.write_text('{"')
            self.assertEqual(main(['verify', str(rules), str(proof)]), 2)
            proof.write_text(json.dumps({'format': 'fork-normal/1'}))
            self.assertEqual(main(['verify', str(rules), str(proof)]), 2)

if __name__ == '__main__':
    unittest.main()
