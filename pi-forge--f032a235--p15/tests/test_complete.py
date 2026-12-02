import unittest
from pathlib import Path
from piforge import Invalid, derive, verify
from piforge.complete import complete
from piforge.model import read_json

ROOT = Path(__file__).resolve().parents[1]


class Completion(unittest.TestCase):
    def test_drag_and_limit(self):
        spec = read_json(ROOT/'examples/drag.json')
        out = complete(spec, ['rho','v'])
        self.assertFalse(out['truncated'])
        self.assertEqual([r['added'] for r in out['completions']], [['F'],['ell'],['mu']])
        for row in out['completions']:
            verify(dict(spec,repeating=row['repeating']),row['certificate'])
        self.assertTrue(complete(spec, ['rho','v'],1)['truncated'])
        self.assertFalse(complete(spec, ['rho','v'],3)['truncated'])
        with self.assertRaisesRegex(Invalid, 'need 3'):
            derive(dict(spec,repeating=['rho','v']))

    def test_rank_zero_dependence_and_full_rank(self):
        spec = read_json(ROOT/'examples/dimensionless.json')
        with self.assertRaisesRegex(Invalid, 'witnesses dependence'):
            complete(spec, [spec['variables'][0]['name']])
        self.assertEqual(complete(spec, [])['completions'][0]['repeating'], [])
        spec = dict(dimensions=['L'],variables=[dict(name='x',powers={'L':1})])
        self.assertEqual(complete(spec, [])['completions'][0]['certificate']['nullity'], 0)
        spec['variables'].append(dict(name='y',powers={'L':2}))
        with self.assertRaisesRegex(Invalid, r'y/x\^2'):
            complete(spec,['x','y'])
        with self.assertRaisesRegex(Invalid, 'duplicate'):
            complete(spec,['x','x'])
