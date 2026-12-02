import unittest
from test_kernel import cli
from calculus import MAX_CHARS, parse, run


class ResourceBoundaries(unittest.TestCase):
    def test_canonical_render_remains_parseable_at_boundary(self):
        source = "f(" + "a" * 8190 + " " + "b" * 8190 + ")"
        self.assertEqual(len(source), MAX_CHARS)
        result = cli(source)
        self.assertEqual(result.returncode, 2)
        self.assertIn("canonical", result.stderr)

    def test_growth_past_render_limit_is_diagnosed(self):
        result = cli("(λx.x x) " + "a" * 8200)
        self.assertEqual(result.returncode, 2)
        self.assertIn("canonical", result.stderr)

    def test_largest_legal_canonical_term_roundtrips(self):
        name = "a" * MAX_CHARS
        result = run(parse(name), 0)
        self.assertEqual(parse(result["final"]["named"]), parse(name))
