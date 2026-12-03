"""V2: pinned reviewer examples and independent rejection of false accounting."""
import copy
import unittest

from clock import compare, load_json, validate
from tickcheck import check


class BudgetTests(unittest.TestCase):
    def test_three_review_cases(self):
        for name, expected in (
            ('late', [(24, 7, 31, 1), (16, 19, 35, 3)]),
            ('tail-c', [(24, 0, 24, 1), (20, 6, 26, 2)]),
            ('mid-idle', [(25, 5, 30, 2), (21, 10, 31, 3)]),
        ):
            with self.subTest(name=name):
                data = validate(load_json(f'examples/{name}.json'))
                report = compare(data, with_budget=True)
                check(data, report)
                for trace, want in zip(report.values(), expected):
                    b = trace['budget']
                    self.assertEqual((b['busy'], b['idle'], trace['finish'],
                                      sum(r['hit'] for r in trace['services'])), want)

    def test_initial_closed_and_retained_row(self):
        data = load_json('examples/mid-idle.json')
        trace = compare(data, with_budget=True)
        self.assertEqual(trace['hit_first']['budget']['gaps'],
                         [dict(start=0, end=5, open_row=None), dict(start=20, end=25, open_row='A')])
        check(data, trace)

    def test_gap_corruption(self):
        data = load_json('examples/late.json')
        original = compare(data, with_budget=True)
        for edits in [{'busy': 17}, {'idle': 7}, {'gaps': [dict(start=11, end=30, open_row='A')]}]:
            bad = copy.deepcopy(original)
            bad['hit_first']['budget'].update(edits)
            with self.assertRaisesRegex(ValueError, 'hit_first.budget'):
                check(data, bad)
        del bad['hit_first']['budget']
        with self.assertRaisesRegex(ValueError, 'hit_first'):
            check(data, bad)

    def test_wait_service_response(self):
        data = load_json('examples/late.json')
        report = compare(data, with_budget=True)
        tails = [t['services'][-1] for t in report.values()]
        self.assertEqual([(r['wait'], r['service'], r['response']) for r in tails], [(0, 1, 1), (0, 5, 5)])


if __name__ == '__main__':
    unittest.main(verbosity=2)
