import json
import unittest
from pathlib import Path
from binding import Grammar, exhaustive, report

class BindingTests(unittest.TestCase):
    def setUp(self):
        self.table = json.loads(Path('examples/mixed.json').read_text())['table']
        self.g = Grammar(self.table)

    def test_mixed_direction(self):
        self.assertEqual(self.g.parse('a@b+c'), ('@', 'a', ('+', 'b', 'c')))
        self.assertEqual(self.g.parse('a+b@c'), ('@', ('+', 'a', 'b'), 'c'))

    def test_asymmetric_power(self):
        self.assertEqual(self.g.parse('-a**-b'), ('-', ('**', 'a', ('-', 'b'))))

    def test_nonlocal_prefix(self):
        t = ('+', ('**', 'a', ('~', 'b')), 'c')
        text, _ = exhaustive(self.g, t)
        self.assertEqual(text.count('('), 1)
        self.assertEqual(self.g.parse(text), t)

    def test_witnesses(self):
        r = report(json.loads(Path('examples/mixed.json').read_text()))
        self.assertEqual(r['minimum_pairs'], 2)
        self.assertEqual(r['ast'], r['reparsed'])
        for w in r['witnesses']:
            self.assertNotEqual(self.g.parse(w['without_pair']), r['ast'])

    def test_illegal_inputs(self):
        for expr in ('a b', 'a @', '(a', 'a)', 'a * b', ''):
            with self.subTest(expr=expr), self.assertRaises(ValueError):
                self.g.parse(expr)

if __name__ == '__main__':
    unittest.main()
