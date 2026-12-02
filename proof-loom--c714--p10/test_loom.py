"""Independent four-world bit-mask oracle, certificate mutation and grammar tests."""
import copy
import random
import unittest

from checker import verify
from explain import inspect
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

    def test_deeper_three_atom_truth_tables(self):
        rng = random.Random(71410)
        operations = ['!', '&', '|', '->']
        bits = {'p': 0xf0, 'q': 0xcc, 'r': 0xaa}

        def build(depth):
            if depth == 0 or rng.random() < 0.3:
                atom = rng.choice(list(bits))
                return atom, bits[atom]
            op = rng.choice(operations)
            a, x = build(depth - 1)
            if op == '!':
                return f'!{a}', x ^ 0xff
            b, y = build(depth - 1)
            table = {'&': x & y, '|': x | y, '->': (x ^ 0xff) | y}
            return f'({a}{op}{b})', table[op]

        for _ in range(1000):
            text, mask = build(4)
            cert = solve(text)
            self.assertEqual(cert['kind'], 'proof' if mask == 255 else 'countermodel', text)
            verify(cert, text)
            if mask != 255:
                model = cert['assignment']
                row = sum(int(model.get(name, False)) << index for index, name in enumerate('rqp'))
                self.assertFalse(mask & (1 << row), text)

    def test_individual_lessons_and_branch_order(self):
        cert = solve('((p -> q) & p) -> q')
        lesson = inspect(cert, '1.1.1')
        self.assertIn('premise 1.1.1.1   p ⊢ p, q', lesson)
        self.assertIn('premise 1.1.1.2   p, q ⊢ q', lesson)
        with self.assertRaisesRegex(ValueError, 'no step'):
            inspect(cert, '1.2')
        # Select the left premise, corrupt its sibling. Explanation still checks both.
        cert['root']['children'][0]['children'][0]['children'].reverse()
        with self.assertRaisesRegex(ValueError, 'identity'):
            inspect(cert, '1.1.1.1')
        witness = solve('((p -> q) & q) -> p')
        self.assertIn('((p -> q) & q) = true', inspect(witness, '1.1'))
        self.assertIn('(((p -> q) & q) -> p) = false', inspect(witness))
        with self.assertRaisesRegex(ValueError, 'no subexpression'):
            inspect(witness, '1.2.2')

    def test_all_rule_types_in_verified_trees(self):
        examples = ['p -> p', 'p -> (p & p)', '((p -> q) & p) -> q',
                    '(p | p) -> p', '(p & q) -> p', 'p | !p', '!(p | q) -> !p']
        rules = set()
        for text in examples:
            verify(solve(text), text, lambda path, context, rule, focus: rules.add(rule))
        self.assertEqual(rules, {'id', 'notL', 'notR', 'andL', 'andR', 'orL', 'orR', 'impL', 'impR'})

    def test_connective_precedence_and_failure(self):
        self.assertEqual(show(parse('¬p ∧ q ∨ r → s → t')), '(((!p & q) | r) -> (s -> t))')
        for bad in ['', '(x', 'x)', 'p ->', 'p & | q', 'x 42', 'x + y']:
            with self.assertRaises(ValueError):
                solve(bad)
        with self.assertRaisesRegex(ValueError, 'unknown'):
            solve('p | !p', budget=1)


if __name__ == '__main__':
    unittest.main()
