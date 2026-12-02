import copy
import itertools
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from action import BudgetExceeded, action, inverse, reduce_product
from replay import single_image, verify


ROOT = Path(__file__).resolve().parent


def cli(*args):
    return subprocess.run([sys.executable, str(ROOT / "braid.py"), *args], capture_output=True, text=True)


class BraidTests(unittest.TestCase):
    def test_inverse_words(self):
        for w in itertools.product((1, 2, -1, -2), repeat=6):
            self.assertEqual(action(3, w + inverse(w)), ((1,), (2,), (3,)))

    def test_presentation(self):
        for n in range(3, 10):
            for i in range(1, n - 1):
                self.assertEqual(action(n, [i, i+1, i]), action(n, [i+1, i, i+1]))
                for j in range(i+2, n):
                    self.assertEqual(action(n, [i, -j]), action(n, [-j, i]))

    def test_basis_and_boundary(self):
        for w in itertools.product((1, 2, -1, -2), repeat=5):
            images = action(3, w)
            self.assertEqual(reduce_product(*images), (1, 2, 3))
            for g in range(1, 4):
                self.assertEqual(list(images[g-1]), single_image(w, g, 1000))

    def test_cli_equal(self):
        p = cli("compare", "--strands=4", "--left=3 1 2 1 -3", "--right=3 2 1 2 -3", "--json", "--images")
        self.assertEqual(p.returncode, 0, p.stderr)
        d = json.loads(p.stdout)
        self.assertTrue(d["equivalent"])
        self.assertEqual(d["left_images"], d["right_images"])

    def test_replay_and_tampering(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "proof.json"
            p = cli("compare", "--strands=3", "--left=1 1 2 2 -1 -1 -2 -2", "--right=", "--certificate", str(path))
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertEqual(cli("verify", str(path)).returncode, 0)
            proof = json.loads(path.read_text())
            for key, bad in (("strands", True), ("generator", 0), ("right_image", [False]), ("left", []), ("schema", "other")):
                altered = copy.deepcopy(proof)
                altered[key] = bad
                with self.assertRaises(ValueError, msg=key):
                    verify(altered, 1000)
            with self.assertRaises(BudgetExceeded):
                verify(proof, 2)

    def test_expected_statement(self):
        cert = str(ROOT / "examples" / "pure-commutator.json")
        left = "--expect-left=1 1 2 2 -1 -1 -2 -2"
        p = cli("verify", cert, "--expect-strands=3", left, "--expect-right=")
        self.assertEqual(p.returncode, 0, p.stderr)
        for part in ("3 股", "左词 1 1 2 2 -1 -1 -2 -2", "右词 ∅"):
            self.assertIn(part, p.stdout)
        self.assertEqual(cli("verify", cert, "--expect-strands=3", left, "--expect-right=1").returncode, 2)
        self.assertEqual(cli("verify", cert, left).returncode, 2)

    def test_input_and_budget(self):
        for args in [("--strands=1", "--left=", "--right="), ("--strands=3", "--left=0", "--right="),
                     ("--strands=3", "--left=", "--right=3"), ("--strands=3", "--left=1.2", "--right=")]:
            self.assertEqual(cli("compare", *args).returncode, 2)
        p = cli("compare", "--strands=3", "--left=1 -2 1 -2 1 -2 1 -2", "--right=", "--max-letters=35")
        self.assertEqual(p.returncode, 3, p.stderr)
        self.assertIn("未决", p.stderr)
        self.assertEqual(action(256, [255, -255]), action(256, []))
        self.assertEqual(action(2, [1], max_letters=4), ((1, 2, -1), (1,)))


if __name__ == "__main__":
    unittest.main()
