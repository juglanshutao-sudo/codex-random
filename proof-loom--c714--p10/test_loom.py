"""Independent four-world bit-mask oracle, certificate mutation and grammar tests."""
import copy
import unittest

from checker import verify
from prover import solve
from syntax import parse, show


class Decisions(unittest.TestCase):
    def test_two_connective_oracle(self):
        # The four bits enumerate (p,q) = 00, 01, 10, 11 from low to high.
        by_size = [[('p', 12), ('q', 10)]]
        for size in range(1, 3):
            level = [(f'!({a})', mask ^ 15) for a, mask in by_size[size - 1]]
            for left_size in range(size):
                for a, x in by_size[left_size]:
                    for b, y in by_size[size - left_size - 1]:
                        for op, value in [('&', x & y), ('|', x | y), ('->', (x ^ 15) | y)]:
                            level.append((f'({a} {op} {b})', value))
            by_size.append(level)
        examined = 0
        for level in by_size:
            for text, mask in level:
                cert = solve(text)
                with self.subTest(text=text):
                    self.assertEqual(cert['kind'], 'proof' if mask == 15 else 'countermodel')
                    if mask != 15:
                        v = cert['assignment']
                        row = 2 * v.get('p', False) + v.get('q', False)
                        self.assertFalse(mask & (1 << row))
                    verify(cert, text)
                examined += 1
        self.assertEqual(examined, 198)

    def test_rule_and_witness_mutation(self):
        cert = solve('((p -> q) & p) -> q')
        node = cert['root']['children'][0]['children'][0]
        self.assertEqual(node['rule'], 'impL')
        for update in [{'children': node['children'][:1]}, {'rule': 'impR'}, {'focus': 'p'}]:
            bad = copy.deepcopy(cert)
            bad['root']['children'][0]['children'][0].update(update)
            with self.assertRaises(ValueError):
                verify(bad)
        for assignment in [{'p': True}, {'p': 0}, {}, {'p': False, 'q': True}]:
            bad = dict(solve('p'), assignment=assignment)
            with self.assertRaises(ValueError):
                verify(bad)
        with self.assertRaises(ValueError):
            verify(cert, 'q -> p')

    def test_connective_precedence_and_failure(self):
        self.assertEqual(show(parse('¬p ∧ q ∨ r → s → t')), '(((!p & q) | r) -> (s -> t))')
        for bad in ['', '(x', 'x)', 'p ->', 'p & | q', 'x 42', 'x + y']:
            with self.assertRaises(ValueError):
                solve(bad)
        with self.assertRaisesRegex(ValueError, 'unknown'):
            solve('p | !p', budget=1)


if __name__ == '__main__':
    unittest.main()
