import json
import unittest
from pathlib import Path
from binding import Grammar, exhaustive, report, unique_object
from optimal import minimum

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

    def test_optimal_grouping_tie(self):
        t = ('+', ('**', 'a', ('~', 'b')), 'c')
        self.assertEqual(minimum(self.g, t)[0], 'a ** (~ b) + c')
        self.assertEqual(exhaustive(self.g, t)[0], '(a ** ~ b) + c')

    def test_large_right_spine(self):
        t = 'a'
        for i in range(120):
            t = ('+', 'a', t)
        text, states = minimum(self.g, t)
        self.assertEqual(text.count('('), 119)
        self.assertEqual(self.g.parse(text), t)
        self.assertLess(states, 300)

    def test_duplicate_spec(self):
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            json.loads('{"prefix":{"-":1,"-":2},"infix":{}}', object_pairs_hook=unique_object)

    def test_source_type_cli(self):
        import subprocess
        import sys
        for value in ([1], {}, 12, None, ""):
            request = json.dumps({'table': self.table, 'source': value})
            result = subprocess.run([sys.executable, '-B', 'binding.py', '-'],
                                    input=request, text=True, capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, '')
            self.assertTrue(result.stderr.startswith('binding: '))
            self.assertNotIn('Traceback', result.stderr)

    def test_illegal_inputs(self):
        for expr in ('a b', 'a @', '(a', 'a)', 'a * b', ''):
            with self.subTest(expr=expr), self.assertRaises(ValueError):
                self.g.parse(expr)

if __name__ == '__main__':
    unittest.main()
