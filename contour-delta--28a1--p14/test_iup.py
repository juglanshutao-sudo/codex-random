import importlib.util
import unittest
from fractions import Fraction as F


class Rules(unittest.TestCase):
    def test_ring_axis_and_degenerate_rules(self):
        self.assertIsNotNone(importlib.util.find_spec('iup'), '还没有逐点推断模块')
        from iup import infer
        coords = [(4, 5), (2, 0), (3, -1), (2, 10), (2, 12)]
        given = [None, (7, 2), None, (4, 8), None]
        traced = infer(coords, given)
        self.assertEqual([r['delta'] for r in traced], [(0, 5), (7, 2), (0, 2), (4, 8), (0, 8)])
        self.assertEqual(traced[0]['neighbors'], (3, 1))
        self.assertEqual(traced[0]['rules'], ('same_coord_conflict', 'interpolate'))
        self.assertEqual(infer(coords, [None] * 5)[2]['delta'], (0, 0))
        self.assertEqual(infer(coords, [None, (2, -3), None, None, None])[4]['delta'], (2, -3))
        self.assertEqual(infer([(0, 0), (1, 2), (3, 0)], [(2, 6), None, (3, 6)])[1]['delta'], (F(7, 3), 6))

    def test_optimum_and_tied_solutions(self):
        self.assertIsNotNone(importlib.util.find_spec('iup'), '还没有最少锚点求解模块')
        from iup import optimize
        p = [(0, 0), (1, 2), (2, 0)]
        d = [(4, 0)] * 3
        opt = optimize(p, d, F(0))
        self.assertEqual((opt['anchors'], opt['mandatory'], opt['solutions']), ([0], [], 3))
        self.assertEqual(optimize(p, d, F(4))['anchors'], [])
        self.assertIsNone(optimize(p, [(1, 2), (4, 0), (3, 3)], F(0), allowed={0}))


class InputAndWorkflow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import json
        from pathlib import Path
        cls.glyph = json.loads(Path('examples/aperture.json').read_text())
        cls.sparse = json.loads(Path('examples/sparse.json').read_text())

    def test_documented_aperture_outcome(self):
        from contour import analyze
        outer, counter = analyze(self.glyph)['contours']
        self.assertEqual((outer['first_failure'], outer['max_error']), (7, 44))
        self.assertEqual(outer['optimal']['anchors'], [0, 2, 5, 7])
        self.assertEqual(outer['optimal']['mandatory'], [0, 5])
        self.assertEqual(outer['optimal']['solutions'], 4)
        self.assertIsNone(outer['deletion_only'])
        self.assertEqual(counter['optimal']['mandatory'], [0, 1, 2])

    def test_drop_is_local_and_target_survives(self):
        from contour import analyze
        a, b = analyze(self.glyph, drops=['1:1'])['contours']
        self.assertEqual(a, analyze(self.glyph)['contours'][0])
        self.assertEqual(b['first_failure'], 1)
        self.assertEqual(b['optimal']['mandatory'], [0, 1, 2])

    def test_unknown_target_and_xml(self):
        from contour import analyze
        from specimen import render
        from xml.etree.ElementTree import fromstring
        report = analyze(dict(self.sparse, title='A & B <探针>'))
        self.assertIsNone(report['contours'][0]['max_error'])
        self.assertIsNone(report['contours'][0]['optimal'])
        svg = fromstring(render(report))
        self.assertIn('A & B <探针>', svg[0].text)

    def test_all_and_only_deletion(self):
        from contour import analyze
        c = {'coords': [[0, 0], [1, 0], [2, 0]], 'deltas': [[0,0],[2,0],[4,0]]}
        r, = analyze({'contours':[c]})['contours']
        self.assertEqual(r['deletion_only']['further_removable'], 1)
        r, = analyze({'contours':[c]}, drops=['0:1'])['contours']
        self.assertEqual(r['deletion_only']['further_removable'], 0)

    def test_tolerance_is_euclidean_and_inclusive(self):
        from iup import optimize
        self.assertEqual(optimize([(0,0)], [(3,4)], F(5))['anchors'], [])
        self.assertEqual(optimize([(0,0)], [(3,4)], F('4.999999'))['anchors'], [0])

    def test_bad_cases(self):
        from contour import analyze, InputError
        c = {'coords': [[1, 2]], 'deltas': [[3, 4]]}
        bad = [dict(c, deltas=[]), dict(c, coords=[[1, True]]), dict(c, target=[[3, 8]]),
               dict(c, coords=[[65536, 1]]), dict(c, name='a\x01b'), dict(c, coords=[[0,0]] * 65)]
        for row in bad:
            with self.subTest(row=row), self.assertRaises(InputError):
                analyze({'contours': [row]})
        for tol in ['nan', 'inf', '-1', '.0000001', True]:
            with self.subTest(tol=tol), self.assertRaises(InputError):
                analyze({'contours': [c]}, tol)
        for drop in ['1:0','0:4','hi','0:-1']:
            with self.subTest(drop=drop), self.assertRaises(InputError):
                analyze({'contours': [c]}, drops=[drop])

    def test_opentype_figure_5(self):
        import json
        from pathlib import Path
        from contour import analyze
        c, = analyze(json.loads(Path('examples/opentype-fig5.json').read_text()))['contours']
        self.assertEqual(c['points'][1]['delta'], ['21/2', -57])
        self.assertEqual(c['points'][1]['rules'], ('interpolate', 'clamp_low'))
