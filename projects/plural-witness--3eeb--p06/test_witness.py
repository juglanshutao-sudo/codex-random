from pathlib import Path
import subprocess
import sys
import unittest

from plural_rule import MAX_N, Parser, RuleError, value
from plural_witness import audit
from coverage_plan import plan

HERE = Path(__file__).resolve().parent
TWO = 'msgid ""\nmsgstr "Plural-Forms: nplurals=2; plural=n != 1;\\n"\n'
PAIR = 'msgid "one"\nmsgid_plural "many"\nmsgstr[0] "uno"\nmsgstr[1] "muchos"\n'


class Semantics(unittest.TestCase):
    def test_operator_precedence(self):
        examples = [("5+2*3", 11), ("10/2/2", 2), ("3==1<2", 0),
                    ("0||1&&0", 0), ("!0+1", 2), ("5&&7", 1), ("0-1", MAX_N),
                    ("1?0?3:4:5", 4), ("0?3:0?4:5", 5), ("42%5", 2)]
        for source, result in examples:
            with self.subTest(source):
                self.assertEqual(value(Parser(source).parse(), 0), result)

    def test_short_circuit(self):
        for source in ("n && 1/n", "!n || 1/n", "n ? 1/n : 0"):
            value(Parser(source).parse(), 0)
        with self.assertRaisesRegex(RuleError, "division by zero"):
            value(Parser("1/n").parse(), 0)

    def test_invalid_expressions(self):
        for source in ("", "n+1 n", "-1", "n ? 1", "n()", "other", "2.2", "1;1",
                       "9" * 25, "("*150 + "n" + ")"*150):
            with self.subTest(source), self.assertRaises(RuleError):
                Parser(source).parse()


class Catalog(unittest.TestCase):
    def test_real_catalog(self):
        report = audit((HERE / "examples/django-pl.po").read_text(), "django")
        self.assertEqual(report["plural_entries"], 5)
        self.assertEqual([f["witness"] for f in report["forms"]], [1, 2, 0, None])
        self.assertEqual([i for i in report["diagnostics"] if i["severity"] == "error"], [])

    def test_rare_witness_and_diagnostics(self):
        report = audit((HERE / "examples/incomplete.po").read_text(), "example", at=[1000000])
        errors = {p["code"]: p for p in report["diagnostics"]}
        self.assertEqual(errors["empty"]["witness"], 1000000)
        self.assertEqual(errors["missing"]["line"], 8)
        self.assertEqual(errors["extra"]["index"], 3)

    def test_drafts_obsolete_contexts(self):
        text = TWO + '\n#, fuzzy\n' + PAIR.replace('"muchos"', '""') + '\n#~ msgid "old"\n#~ msgstr ""\n'
        self.assertEqual(audit(text, "file")["diagnostics"], [])
        self.assertEqual(audit(text, "file")["fuzzy_skipped"], 1)
        self.assertEqual(audit(text, "file", include_fuzzy=True)["diagnostics"][0]["code"], "empty")

    def test_missing_rule(self):
        plain = 'msgid ""\nmsgstr ""\n\n'
        self.assertEqual(audit(plain + PAIR, "a")["diagnostics"][0]["code"], "missing-rule")
        self.assertEqual(audit(plain + 'msgid "a"\nmsgstr "b"\n', "a")["diagnostics"], [])

    def test_bad_catalog(self):
        for tail in ['foo "x"', 'msgid "open', 'msgid "x"\nmsgstr "a"\nmsgstr "b"']:
            self.assertEqual(audit(TWO+'\n'+tail, "a")["diagnostics"][0]["code"], "catalog-syntax")

    def test_runtime_failures(self):
        bad = TWO.replace("n != 1", "(n==1 ? 42 : 2/n)")
        found = {p["code"]: p for p in audit(bad, "a")["diagnostics"]}
        self.assertEqual(found["arithmetic"]["n"], 0)
        self.assertEqual(found["out-of-range"]["n"], 1)

    def test_blank_lines_within_entries(self):
        fuzzy = PAIR.replace('msgstr[1] "muchos"', '\nmsgstr[1] ""\n\n"muchos"')
        text = TWO + '\n#, fuzzy\n\n' + fuzzy + PAIR.replace('"one"', '"different"')
        active = audit(text, "a")
        self.assertEqual((active["plural_entries"], active["fuzzy_skipped"], active["diagnostics"]), (1, 1, []))
        full = audit(text, "a", include_fuzzy=True)
        self.assertEqual((full["plural_entries"], full["diagnostics"]), (2, []))

    def test_physical_header_line(self):
        report = audit((HERE / "examples/django-pl.po").read_text(), "django")
        self.assertEqual((report["diagnostics"][0]["line"], report["diagnostics"][0]["code"]),
                         (32, "unreachable"))
        self.assertEqual((report["coverage"]["cutover"], report["coverage"]["period"]), (2, 100))

    def test_duplicate_and_malformed(self):
        self.assertEqual(audit(TWO + PAIR + PAIR, "a")["diagnostics"][0]["code"], "duplicate-entry")
        self.assertEqual(audit(TWO + 'msgid "unfinished"', "a")["diagnostics"][0]["code"], "missing-msgstr")
        self.assertEqual(audit(TWO + '\nmsgid "x"\nmsgstr[1] ""\nmsgid_plural "xs"', "a")["diagnostics"][0]["code"], "catalog-syntax")

    def test_period_proof_and_sampled_limit(self):
        tree = Parser("n<16 ? 0 : n%4==1 && n%6==5 ? 1 : 2").parse()
        points, meta = plan(tree, 0, set())
        self.assertEqual((meta["cutover"], meta["period"]), (17, 12))
        self.assertTrue(set(range(29)).issubset(points))
        for n in (17, 18, 59, 1000001, MAX_N-13):
            self.assertEqual(value(tree, n), value(tree, n+12))
        raw = audit(TWO.replace("n != 1", "(n / 3 == 9999)"), "a", scan=0)
        self.assertEqual(raw["coverage"]["mode"], "sampled")
        self.assertIn("unobserved", [issue["code"] for issue in raw["diagnostics"]])
        huge = audit(TWO.replace("n != 1", "n>1001 && n%1000000==17"), "a", scan=0)
        self.assertEqual(huge["forms"][1]["witness"], 1000017)
        self.assertEqual(huge["coverage"]["mode"], "sampled")

    def test_cli_statuses(self):
        for path, options, status in [
            ("examples/django-pl.po", [], 0), ("examples/django-pl.po", ["--strict"], 1),
            ("examples/incomplete.po", [], 1), ("no-such-catalog.po", [], 2),
            ("examples/django-pl.po", ["--at", "-1"], 2),
        ]:
            p = subprocess.run([sys.executable, "-B", "plural_witness.py", path, *options],
                               cwd=HERE, capture_output=True)
            self.assertEqual(p.returncode, status, (p.stdout,p.stderr))


if __name__ == "__main__":
    unittest.main()
