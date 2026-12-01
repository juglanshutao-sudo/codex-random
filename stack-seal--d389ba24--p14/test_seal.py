import itertools
import unittest
from pathlib import Path

from effects import signature
from seal import compile_source, execute


def run(source, values):
    defs, main, _, types = compile_source(source)
    return execute(defs, main, types, values)


class SealTests(unittest.TestCase):
    def test_polymorphic_calls(self):
        self.assertEqual(run(Path('examples/choose.seal').read_text(), []), [13, True])

    def test_branch_shape_and_types(self):
        for program in ['if dup else drop end', 'if true else 1 end',
                        '1 if else end', ': same = ; 1 true same']:
            with self.subTest(program=program), self.assertRaisesRegex(ValueError,r'\d+:\d+:'):
                compile_source(program)

    def test_source_location(self):
        with self.assertRaisesRegex(ValueError, r'2:5: \+: incompatible types'):
            compile_source('true\n  1 +')

    def test_input_contract(self):
        for values in [None, [True, 1], [1], [1, 1.1]]:
            with self.assertRaises(ValueError):
                run('+', values)
        self.assertEqual(run('+', [False, 3, 4]), [False, 7])

    def test_nested_branches(self):
        self.assertEqual(run('if if 3 else 1 end else drop 2 end',
                             [True, False]), [2])

    def test_definitions_and_limits(self):
        for p in [': if 1 ;', ': x x ;', '1 : x ;', ': x ; : x ;', 'if drop else', ';']:
            with self.assertRaises(ValueError):
                compile_source(p)
        d, m, _, e = compile_source(': twice 1 1 ; twice twice')
        with self.assertRaisesRegex(ValueError, 'step limit'):
            execute(d, m, e, [], 3)

    def test_branch_input_type(self):
        self.assertEqual(signature(compile_source('if drop else 1 + drop end')[3]),
                         'ρ Int Bool -- ρ')

    def test_small_straight_line_oracle(self):
        # Independent forward evaluation; each safe concrete execution must
        # pass static checking, and each checked invocation must execute safely.
        for ops in itertools.product(['dup','drop','+','1','true'], repeat=3):
            program = ' '.join(ops)
            for base in [[], [True], [2], [2, 3], [False, 2, 4]]:
                expected = base.copy()
                try:
                    for op in ops:
                        if op == '+':
                            b, a = expected.pop(), expected.pop()
                            if type(a) is not int or type(b) is not int:
                                raise TypeError
                            expected.append(a+b)
                        elif op == 'dup':
                            expected.append(expected[-1])
                        elif op == 'drop':
                            expected.pop()
                        else:
                            expected.append(True if op == 'true' else 1)
                except (IndexError,TypeError):
                    with self.assertRaises(ValueError):
                        run(program, base)
                else:
                    self.assertEqual(run(program, base), expected)
