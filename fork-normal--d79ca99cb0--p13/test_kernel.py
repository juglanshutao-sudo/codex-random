import unittest
from terms import apply, match, overlaps, parse, read_rules, unify

class Kernel(unittest.TestCase):
    def test_indirect_occurs(self):
        self.assertIsNone(unify(parse('p(?x,?x)'), parse('p(g(?z),?z)')))

    def test_var_separation(self):
        rs = read_rules('a: f(?x,g(?y)) -> ?x\nb: f(h(?x),?x) -> ?x')
        [(d, peak, l, r)] = list(overlaps(rs))
        self.assertEqual(str(peak), 'f(h(g(?A_y)),g(?A_y))')
        self.assertEqual(l, apply(rs[0], peak, ()))
        self.assertEqual(r, apply(rs[1], peak, ()))

    def test_proper_self(self):
        [(d, *_)] = overlaps(read_rules('a: f(f(?x)) -> h(?x)'))
        self.assertEqual([1], d['position'])

    def test_rigid_match(self):
        self.assertIsNone(match(parse('g(a)'), parse('g(?a)')))
        self.assertIsNone(match(parse('g(?x,?x)'), parse('g(a,b)')))
        [r] = read_rules('unwrap: g(?x) -> ?x')
        self.assertEqual(str(apply(r, parse('g(f(?x))'), ())), 'f(?x)')

    def test_invalid(self):
        for source in ['a: f -> ?free','a: ?v -> a','a: f -> f(a)','r: a -> b\nr: b -> a',
                       'x: f(,) -> q', 'x: ?v(x) -> a', 'r: a b -> c']:
            with self.subTest(source=source), self.assertRaises(ValueError):
                read_rules(source)

if __name__ == '__main__':
    unittest.main()
