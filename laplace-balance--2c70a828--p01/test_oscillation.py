import json
from decimal import Decimal as D, localcontext
from pathlib import Path
import unittest

from oscillation import compare, run


class OscillationStudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.output = run()

    def test_matched_grid_counts_and_error_identity(self):
        with localcontext() as ctx:
            ctx.prec = 215
            for summary in self.output['orders']:
                block = [row for row in self.output['grid'] if row['order'] == summary['order']]
                self.assertEqual(len(block), 41)
                for method, totals in summary['methods'].items():
                    hits = 0
                    for row in block:
                        cell = row['methods'][method]
                        total = D(cell['total_signed'])
                        self.assertLess(abs(total - D(cell['arithmetic_signed']) - D(row['approximation_signed'])),
                                        D('1e-145'))
                        hits += abs(total) <= D('1e-6')
                    self.assertEqual(totals['within_tolerance'], hits)
                    self.assertEqual(sum(totals['dominance_counts'].values()), 41)
        self.assertEqual(len(self.output['review_selected_witness']), 3)
        self.assertNotIn('6.4961854', [row['time'] for row in self.output['grid']])

    def test_each_crossing_has_signed_replayable_endpoints(self):
        for summary in self.output['orders']:
            for edge in summary['crossings']:
                a = D(edge['left'])
                b = D(edge['right'])
                self.assertGreaterEqual(b, a)
                self.assertLessEqual(b - a, D('1e-12'))
                ea = D(compare(a, summary['order'], 100)['approximation_signed'])
                eb = D(compare(b, summary['order'], 100)['approximation_signed'])
                self.assertLessEqual(ea * eb, 0)
                self.assertEqual((ea, eb), (D(edge['left_error']), D(edge['right_error'])))

    def test_external_error_at_review_selected_and_holdout_points(self):
        reference = Path(__file__).parent / 'evidence/v3/external.json'
        for control in json.loads(reference.read_text())['rows']:
            row = compare(D(control['time']), control['order'], 100)
            self.assertLess(abs(D(row['approximation_signed']) - D(control['finite_order_signed_error'])),
                            D('1e-24'))
            self.assertLess(abs(D(control['contour_to_analytic'])), D('1e-65'))


if __name__ == '__main__':
    unittest.main()
