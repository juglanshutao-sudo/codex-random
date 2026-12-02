import copy
import unittest

from folio import audit, impose


class FoldTest(unittest.TestCase):
    def test_two_sheets(self):
        plan = impose(8, 4, 'pack')
        expected = [{'front': [8, 1], 'back': [2, 7]},
                    {'front': [6, 3], 'back': [4, 5]}]
        self.assertEqual(plan['gatherings'], [expected])
        self.assertEqual(audit(plan), list(range(1, 9)))

    def test_corrupted_side(self):
        plan = impose(8, 2, 'pack')
        plan['gatherings'][0][1]['back'].reverse()
        with self.assertRaisesRegex(ValueError, '4'):
            audit(plan)

    def test_padding_and_policies(self):
        for pages in range(1, 130):
            for limit in (1, 2, 3, 4, 7, 16):
                for policy in ('pack', 'balance'):
                    plan = impose(pages, limit, policy)
                    sizes = list(map(len, plan['gatherings']))
                    self.assertLessEqual(max(sizes), limit)
                    if policy == 'balance':
                        self.assertLessEqual(max(sizes) - min(sizes), 1)
                    else:
                        self.assertEqual(sizes[:-1], [limit] * (len(sizes) - 1))
                    self.assertEqual(audit(plan), list(range(1, pages + 1)) + [None] * (-pages % 4))

    def test_reject_unexpected_schema(self):
        original = impose(5, 2, 'pack')
        for name, value in [('pages', True), ('policy', 'bad'), ('capacity', 0),
                            ('gatherings', []), ('gatherings', [[{'front': [1]}]])]:
            corrupted = copy.deepcopy(original)
            corrupted[name] = value
            with self.assertRaises(ValueError):
                audit(corrupted)


if __name__ == '__main__':
    unittest.main(verbosity=2)
