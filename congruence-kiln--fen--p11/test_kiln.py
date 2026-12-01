import copy
import importlib.util
from pathlib import Path
import random
import unittest

class KilnTests(unittest.TestCase):
    def setUp(self):
        for module in ("syntax", "solver", "replay", "oracle"):
            self.assertIsNotNone(importlib.util.find_spec(module), module + " unavailable")
        from syntax import parse
        from solver import solve
        from replay import verify
        self.parse, self.solve, self.verify = parse, solve, verify

    def test_example_proves_and_separates(self):
        p = self.parse(Path("examples/kiln.eq").read_text())
        cert = self.solve(p)
        self.assertEqual(cert["verdicts"], [True, False, True])
        self.verify(p, cert)
        self.assertIn("cong", [s[0] for s in cert["steps"]])

    def test_published_periods(self):
        p = self.parse(Path("examples/periods.eq").read_text())
        c = self.solve(p)
        self.assertEqual(c["verdicts"], [True])
        self.verify(p, c)

    def test_input(self):
        for text in ["? a=b=c", "f(a)=f\n? a=b", "? f(,a)=a", "? F(a!)=b", "a=b"]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                self.parse(text)

    def test_tamper(self):
        p = self.parse("a=b\n? f(a)=f(b)\n? a=c")
        c = self.solve(p)
        corruptions = [
            lambda d: d["steps"].__setitem__(0, ["given", -1]),
            lambda d: d["steps"].__setitem__(-1, ["cong", 0, 0, []]),
            lambda d: d["roots"].__setitem__(0, True),
            lambda d: d["classes"].__setitem__(2, 98765),
            lambda d: d["verdicts"].__setitem__(1, True),
        ]
        for mutate in corruptions:
            fake = copy.deepcopy(c)
            mutate(fake)
            with self.assertRaises(ValueError):
                self.verify(p, fake)

    def test_random_against_oracle(self):
        from oracle import relation
        rng = random.Random(711)
        words = ['a','b','c','f(a)','f(b)','f(c)','f(f(a))','g(a,b)','g(c,b)','g(b,c)']
        for _ in range(60):
            lines = [" = ".join(rng.sample(words, 2)) for _ in range(rng.randrange(6))]
            lines.extend("? "+a+" = "+b for a in words for b in words)
            p = self.parse("\n".join(lines))
            c = self.solve(p)
            expected = relation(p.nodes, p.givens)
            self.assertEqual(c["verdicts"], [(a,b) in expected for a,b in p.queries])
            self.verify(p, c)

    def test_cli_export_and_replay(self):
        from subprocess import run
        import sys
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as tmp:
            target = str(Path(tmp) / 'proof.json')
            solved = run([sys.executable, 'kiln.py', 'solve', 'examples/kiln.eq',
                          '--certificate', target, '--explain', '--classes'], capture_output=True, text=True)
            self.assertEqual(solved.returncode, 0, solved.stderr)
            self.assertIn('NOT ENTAILED', solved.stdout)
            checked = run([sys.executable, 'kiln.py', 'verify', 'examples/kiln.eq', target],
                          capture_output=True, text=True)
            self.assertEqual(checked.returncode, 0, checked.stderr)
            self.assertIn('Verified 3 queries', checked.stdout)
