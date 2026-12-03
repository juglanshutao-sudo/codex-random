import json
from pathlib import Path
import random
import subprocess
import sys
import unittest

from forms import reduce_form

ROOT = Path(__file__).parent


def cli(*args, stdin=None):
    return subprocess.run([sys.executable, "-B", str(ROOT / "desk.py"), *map(str, args)],
                          input=stdin, capture_output=True, text=True, cwd=ROOT)


def sample(form, x, y):
    a, b, c = form
    return a * x * x + b * x * y + c * y * y


def transformed(form, p, q, r, s):
    a, c = sample(form, p, r), sample(form, q, s)
    return a, sample(form, p+q, r+s)-a-c, c


class CLITests(unittest.TestCase):
    def test_enumerate_known_proper_classes(self):
        cases = {-3: [[1, 1, 1]], -4: [[1, 0, 1]], -12: [[1, 0, 3]],
                 -23: [[1, 1, 6], [2, -1, 3], [2, 1, 3]],
                 -20: [[1, 0, 5], [2, 2, 3]]}
        for d, expected in cases.items():
            with self.subTest(d=d):
                run = cli("classes", d)
                self.assertEqual(run.returncode, 0, run.stderr)
                data = json.loads(run.stdout)
                self.assertEqual((data["classes"], data["class_number"]), (expected, len(expected)))

    def test_positive_definiteness_and_discriminant_errors(self):
        for args in [("reduce", -1, 0, -1), ("reduce", 1, 2, 1),
                     ("reduce", 1, 4, 1), ("classes", -5), ("classes", 0)]:
            with self.subTest(args=args):
                run = cli(*args)
                self.assertEqual(run.returncode, 2)
                self.assertTrue(run.stderr)
                self.assertEqual(run.stdout, "")

    def test_certificate_pipe_and_mutations(self):
        issued = cli("reduce", 33, 139, 147)
        self.assertEqual(issued.returncode, 0, issued.stderr)
        cert = json.loads(issued.stdout)
        self.assertEqual(cert["discriminant"], -83)
        ok = cli("verify", "-", stdin=issued.stdout)
        self.assertEqual(ok.returncode, 0, ok.stderr)
        for field, fake in [("matrix", [[1, 0], [0, -1]]), ("reduced", [3, 1, 7]),
                            ("discriminant", -23), ("original", [True, 1, 21])]:
            with self.subTest(field=field):
                result = cli("verify", "-", stdin=json.dumps({**cert, field:fake}))
                self.assertEqual(result.returncode, 2, result.stdout)
                self.assertEqual(result.stdout, "")

    def test_seeded_unimodular_walks(self):
        rng = random.Random(71306)
        for reduced in [(1,1,1), (2,2,3), (3,1,3), (2,-1,3), (2,1,3), (6,0,9)]:
            for trial in range(75):
                p, q, r, s = 1, 0, 0, 1
                for _ in range(12):
                    k = rng.randrange(-10, 11)
                    p, q, r, s = p*k+q, -p, r*k+s, -r
                source = transformed(reduced, p,q,r,s)
                actual, ((h,i),(j,k)) = reduce_form(source)
                self.assertEqual(actual, reduced, (reduced,trial))
                self.assertEqual(h*k-i*j, 1)
                self.assertEqual(transformed(source, h,i,j,k), reduced)
