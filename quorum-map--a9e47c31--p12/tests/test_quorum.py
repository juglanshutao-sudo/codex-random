import copy
import json
import random
import subprocess
import sys
import unittest
from pathlib import Path

from oracle import enumerate_sets

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def encoded(rows):
    return set(map(frozenset, rows))


class QuorumTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue((ROOT / 'quorum.py').is_file(), 'analyzer is missing')
        import quorum
        self.api = quorum

    def compare_oracle(self, policy):
        result = self.api.analyze(policy)
        oracle = enumerate_sets(policy)
        for role, (quorums, cuts) in oracle.items():
            self.assertEqual(encoded(result['roles'][role]['minimal_quorums']), quorums)
            self.assertEqual(encoded(result['roles'][role]['minimal_failure_cuts']), cuts)
        for pair in ('read/write', 'write/write', 'read/read'):
            left, right = pair.split('/')
            intersects = all(a & b for a in oracle[left][0] for b in oracle[right][0])
            check = result['intersections'][pair]
            self.assertEqual(check['all_intersect'], intersects)
            if not intersects:
                a, b = map(frozenset, check['witness'])
                self.assertIn(a, oracle[left][0])
                self.assertIn(b, oracle[right][0])
                self.assertFalse(a & b)
        self.api.verify(policy, result)

    def test_nested_shared_oracle(self):
        self.compare_oracle(json.loads((ROOT / 'examples/shared.json').read_text()))

    def test_seeded_comparison(self):
        rng = random.Random(941)
        def tree(depth):
            if depth == 0 or rng.random() < .3:
                return rng.choice('abcdef')
            children = [tree(depth - 1) for _ in range(rng.randint(1, 4))]
            return {'k': rng.randint(1, len(children)), 'of': children}
        for _ in range(75):
            self.compare_oracle({'read': tree(3), 'write': tree(2)})

    def test_mutated_certificates(self):
        policy = {'read': 'a', 'write': 'b'}
        original = self.api.analyze(policy)
        for change in (
            lambda d: d['roles']['write']['minimal_failure_cuts'].clear(),
            lambda d: d['roles']['read']['minimal_quorums'].append(['a','b']),
            lambda d: d['intersections']['read/write'].update(witness=[['a'],['a']]),
            lambda d: d.update(policy_sha256='changed'),
        ):
            cert = copy.deepcopy(original)
            change(cert)
            with self.assertRaises(ValueError):
                self.api.verify(policy, cert)

    def test_malformed_policies(self):
        for tree in ({'k': True, 'of': ['a']}, {'k':2,'of':['a']}, {}, '', 0, {'k':1,'of':[]}):
            with self.assertRaises(ValueError):
                self.api.analyze({'read': tree,'write': 'a'})

    def test_cli_replay(self):
        policy = ROOT / 'examples/shared.json'
        run = subprocess.run([sys.executable,'-B',str(ROOT/'quorum.py'),'analyze',str(policy)], capture_output=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        verify = subprocess.run([sys.executable,'-B',str(ROOT/'quorum.py'),'verify',str(policy),'-'], input=run.stdout, capture_output=True)
        self.assertEqual(verify.returncode, 0, verify.stderr)


if __name__ == '__main__':
    unittest.main()
