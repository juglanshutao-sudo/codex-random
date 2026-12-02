import copy
from fractions import Fraction as Q
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import replay as check
from propose import propose


def load(name):
    return check.read_json(ROOT / 'examples' / (name + '.json'))


class RootBox(unittest.TestCase):
    def summary(self, name):
        data = load(name)
        return check.replay(data, propose(data))

    def test_four_known_and_published(self):
        for name in ['translated','published']:
            self.assertEqual(self.summary(name)['distinct_lower_bound'], 4)

    def test_ill_conditioned_and_singular(self):
        data = load('near-pair')
        coarse = check.replay(data, propose(data, bits=8))
        self.assertEqual(coarse['verified_boxes'], 0)
        self.assertEqual(self.summary('near-pair')['distinct_lower_bound'], 2)
        self.assertEqual(self.summary('singular')['inconclusive'], ['exact','offset'])

    def test_overlap_and_boundary(self):
        summary = self.summary('overlap')
        self.assertEqual(summary['distinct_lower_bound'], 1)
        self.assertEqual(summary['overlapping_pairs'], [['first','second']])
        self.assertFalse(check.separated([(0,1)],[(1,2)]))

    def test_row_combination_closes_conditioning_gap(self):
        data = load('mixed')
        old = check.replay(data, propose(data, bits=16, form='direct'))
        new = check.replay(data, propose(data, bits=16, form='combined'))
        self.assertEqual((old['verified_boxes'],new['verified_boxes']), (0,1))
        with self.assertRaises(ValueError):
            propose(data, form='undefined')

    def test_existing_direct_proof_is_still_portable(self):
        data = load('published')
        saved = check.read_json(ROOT/'evidence'/'published.proof.json')
        self.assertEqual(check.replay(data,saved)['distinct_lower_bound'], 4)

    def test_unrecognized_certificate_form(self):
        data = load('overlap')
        proof = propose(data)
        proof['records'][0]['witness']['form'] = 'not-implemented'
        with self.assertRaisesRegex(ValueError, 'unknown interval form'):
            check.replay(data,proof)

    def test_exact_powers(self):
        self.assertEqual(check.power((-3,2),2), (0,9))
        self.assertEqual(check.power((-3,-2),2), (4,9))
        self.assertEqual(check.power((-3,2),3), (-27,8))
        self.assertEqual(check.power((-3,2),0), (1,1))

    def test_corrupt_inputs_and_proofs(self):
        data = load('published')
        proof = propose(data)
        for mutate in [lambda p: p['records'][0]['bounds'].update(q='0'),
                       lambda p: p['records'][0]['witness']['radius'].__setitem__(0,'0'),
                       lambda p: p['records'][0]['witness']['preconditioner'].__setitem__(0,[0,0]),
                       lambda p: p['records'].reverse(),
                       lambda p: p.update(system_sha256='0'*64)]:
            broken = copy.deepcopy(proof)
            mutate(broken)
            with self.assertRaises(ValueError):
                check.replay(data, broken)
        for bad in [0.25, True, 'NaN', '1e2']:
            with self.assertRaises(ValueError):
                check.number(bad)

    def test_self_consistent_bad_witness(self):
        data = load('overlap')
        proof = propose(data)
        rec = proof['records'][0]
        system, _ = check.decode(data)
        w = rec['witness']
        # For the identity system, T is constant zero. Here zero sits on a face.
        w.update(center=['1/16','0','0'], radius=['1/16']*3)
        rec['bounds'], _ = check.derive(system, w)
        self.assertEqual(rec['bounds']['q'], '0')
        with self.assertRaisesRegex(ValueError, 'strict inclusion'):
            check.replay(data, proof)
        # q=1 is insufficient, even when the displayed bound is genuine.
        w['preconditioner'][0][0] = '2'
        rec['bounds'], _ = check.derive(system, w)
        with self.assertRaisesRegex(ValueError, 'contraction'):
            check.replay(data, proof)

    def test_distant_reassignment(self):
        data = load('translated')
        proof = propose(data)
        cloned = copy.deepcopy(proof['records'][0])
        cloned['label'] = proof['records'][1]['label']
        proof['records'][1] = cloned
        with self.assertRaisesRegex(ValueError, 'neighborhood'):
            check.replay(data, proof)

    def test_small_residual_without_real_zero(self):
        data = load('singular')
        data['equations'][0].append(['1/1000000000000',0,0])
        self.assertEqual(check.replay(data, propose(data))['verified_boxes'], 0)


if __name__ == '__main__':
    unittest.main()
