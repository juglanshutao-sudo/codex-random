import unittest

from desk.language import SourceError, parse, serialize
from desk.core import run


class Grammar(unittest.TestCase):
    def test_escape_hash_forward_refs_and_unicode_round_trip(self):
        source = r"""
machine text
start z
arc z "#" -> z "a# b" # comment
arc z "\ud83c\udf19" -> z "\n\t\u0000"
final z ""
state z
"""
        machine = parse(source)
        self.assertEqual(run(machine, "#🌙").output, "a# b\n\t\0")
        self.assertEqual(parse(serialize(machine)), machine)

    def test_diagnostics(self):
        header = "machine M\nstate s\nstart s\n"
        cases = [
            ('arc s "" -> s "x"', 7, "one Unicode scalar"),
            ('arc s "ij" -> s ""', 7, "one Unicode scalar"),
            ('arc s "i" -> bad ""', 14, "undeclared state"),
            ('arc s "i" s ""', 11, "expected ->"),
            ('arc s "i" -> s', 15, "expected string"),
            ('foo s', 1, "unknown directive"),
            ('state s', 7, "duplicate state"),
            ('start s', 7, "duplicate start"),
            ('machine M', 9, "duplicate machine"),
            ('state t boo', 9, "unexpected extra token"),
            (r'final s "\udc00"', 9, "unpaired Unicode surrogate"),
            ('arc s "?" -> s "unterminated', 16, "Unterminated string"),
            ('arc s "?" -> s @', 16, "expected identifier"),
        ]
        for line, col, message in cases:
            with self.subTest(line=line), self.assertRaises(SourceError) as ctx:
                parse(header + line, "bad.fst")
            self.assertIn(f"bad.fst:4:{col}:", str(ctx.exception))
            self.assertIn(message, str(ctx.exception))
            self.assertTrue(str(ctx.exception).endswith("^"))

    def test_duplicate_arc_and_final(self):
        for line, phrase in [('arc s "i" -> s ""', 'duplicate transition'), ('final s ""', 'duplicate final')]:
            with self.subTest(line=line), self.assertRaisesRegex(SourceError, phrase):
                parse(f"machine M\nstate s\nstart s\n{line}\n{line}")

    def test_explicit_empty_domain(self):
        m = parse("machine empty\nstate s\nstart s")
        self.assertEqual(run(m, "", True).trace[-1]["kind"], "nonfinal")

    def test_missing_header(self):
        with self.assertRaisesRegex(SourceError, "missing machine"):
            parse("# machine M")
