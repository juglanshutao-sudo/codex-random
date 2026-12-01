import io
import itertools
import unittest

from lattice import Context


class ErrorLocations(unittest.TestCase):
    def test_unterminated_multiline_field(self):
        with self.assertRaisesRegex(ValueError, 'line 3'):
            Context.read(io.StringIO('object,A\n"broken\ncontinued'))


class ImplicationBasis(unittest.TestCase):
    def test_all_two_by_three_contexts_recover_all_closures(self):
        from lattice import closure_basis, infer
        for rows in itertools.product(range(8), repeat=2):
            ctx = Context(['a','b','c'], ['u','v'], rows)
            basis = closure_basis(ctx)
            for premise in range(8):
                self.assertEqual(infer(premise, basis), ctx.closure(premise))
            for index, (premise, _) in enumerate(basis):
                self.assertNotEqual(infer(premise, basis[:index] + basis[index+1:]), ctx.closure(premise))
