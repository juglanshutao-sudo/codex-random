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

    def test_unrelated_query_linear_membership_proofs(self):
        for n in (80, 320):
            p = self.parse(''.join(f'x{i}=x{i+1}\n' for i in range(n)) + '? x0=x0\n')
            c = self.solve(p)
            self.verify(p, c)
            self.assertLessEqual(len(c['steps']), 4*n + 1)

    def test_model_can_evaluate_unseen_applications(self):
        import subprocess, sys
        def query(term):
            return subprocess.run([sys.executable, '-B', 'kiln.py', 'model', 'examples/kiln.eq',
                                   'evidence/kiln.json', '--term', term], text=True, capture_output=True)
        checked = query('fire(fire(shale))')
        self.assertEqual(checked.returncode, 0, checked.stderr)
        self.assertIn('fire(fire(shale)) = class 0', checked.stdout)
        self.assertIn('fire(0) -> 3', checked.stdout)
        self.assertIn('otherwise -> 0', checked.stdout)
        self.assertEqual(query('tray(ash)').returncode, 2)
        self.assertEqual(query('unfamiliar').returncode, 2)

    def test_semantics_over_all_four_value_unary_models(self):
        # Four nodes suffice to realize the quotient of this vocabulary.
        from itertools import combinations, product
        words = ['a','b','f(a)','f(b)']
        pairs = list(combinations(range(4), 2))
        truth_patterns = set()
        for a, b in product(range(4), repeat=2):
            for table in product(range(4), repeat=4):
                values = [a, b, table[a], table[b]]
                truth_patterns.add(tuple(values[i] == values[j] for i,j in pairs))
        for mask in range(1 << len(pairs)):
            active = [k for k in range(len(pairs)) if mask & (1<<k)]
            models = [pattern for pattern in truth_patterns if all(pattern[k] for k in active)]
            eqs = [f'{words[i]}={words[j]}' for i,j in pairs]
            p = self.parse('\n'.join([eqs[k] for k in active] + ['? '+e for e in eqs]))
            c = self.solve(p)
            self.assertEqual(c['verdicts'], [all(m[k] for m in models) for k in range(len(eqs))])
            self.verify(p,c)

    def test_forged_separating_model_even_with_valid_member_proofs(self):
        p = self.parse("a=b\n? f(a)=f(b)")
        # Every membership proof checks in isolation. The purported interpretation
        # still maps its one argument value to two different f-results.
        forged = {"format": "kiln/1", "steps": [["given", 0], ["refl", 0], ["sym", 0],
                                                ["refl", 2], ["refl", 3]],
                  "classes": [0,0,2,3], "members": [1,2,3,4],
                  "roots": [None], "verdicts": [False]}
        with self.assertRaisesRegex(ValueError, "multiple values"):
            self.verify(p, forged)
