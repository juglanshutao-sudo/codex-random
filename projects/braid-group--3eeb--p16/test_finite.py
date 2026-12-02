import copy
import itertools
import json
import tempfile
import unittest
from pathlib import Path

import finite
from action import action
from test_braid import ROOT, cli


EXAMPLE = ROOT / "examples" / "compact.json"


def evaluate(word, assignment):
    """Evaluate an explicit free word on each point, applying factors right to left."""
    result = []
    for point in range(finite.DEGREE):
        for letter in reversed(word):
            row = assignment[abs(letter) - 1]
            point = row[point] if letter > 0 else row.index(point)
        result.append(point)
    return tuple(result)


class FiniteTests(unittest.TestCase):
    def test_all_generator_tables_agree_with_free_word_evaluation(self):
        assignment = json.loads(EXAMPLE.read_text())["assignment"]
        for w in itertools.product((1, -1, 2, -2), repeat=4):
            expected = [evaluate(image, assignment) for image in action(3, w)]
            self.assertEqual(finite.act(assignment, w), expected, w)

    def test_verifier_rejects_tampering(self):
        original = json.loads(EXAMPLE.read_text())
        finite.verify(original)
        for key, value in (("schema", "other"), ("generator", False), ("right", [3]),
                           ("assignment", []), ("left_values", original["right_values"])):
            record = {**original, key: value}
            with self.assertRaises(ValueError, msg=key):
                finite.verify(record)
        for field in ("assignment", "left_values", "right_values"):
            for bad_row in ([False, 1, 2, 3, 4, 5, 6], [0] * 7, list(range(7))):
                record = copy.deepcopy(original)
                record[field][-1] = bad_row
                with self.assertRaises(ValueError, msg=field):
                    finite.verify(record)
        with self.assertRaises(ValueError):
            finite.verify(None)

    def test_compact_cli_and_binding(self):
        args = ("--strands=3", "--left=1 -2 1 -2 1 -2 1 -2", "--right=", "--max-letters=35")
        with tempfile.TemporaryDirectory() as td:
            dest = Path(td) / "certificate.json"
            result = cli("compare", "--compact", "--json", *args, "--certificate", str(dest))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["witness"], json.loads(dest.read_text()))
            bound = ("--expect-strands=3", "--expect-left=1 -2 1 -2 1 -2 1 -2", "--expect-right=")
            checked = cli("verify", str(dest), "--max-letters=1", *bound)
            self.assertEqual(checked.returncode, 0, checked.stderr)
            for extra in (("--expect-left=",), (*bound[:-1], "--expect-right=2")):
                self.assertEqual(cli("verify", str(dest), *extra).returncode, 2)
            for inputs, expected in [(("--compact", "--images", *args), 2),
                                     (("--compact", "--strands=2", "--left=", "--right="), 0),
                                     (("--compact", "--strands=2", "--left=0", "--right="), 2),
                                     (args, 3)]:
                original = dest.read_bytes()
                self.assertEqual(cli("compare", *inputs, "--certificate", str(dest)).returncode, expected)
                self.assertEqual(dest.read_bytes(), original)

    def test_finite_collision_falls_back_to_exact_or_undecided(self):
        # sigma_1^2 conjugates both rows by their product. Its 420th iterate
        # is invisible for every S_7 assignment since the exponent of S_7 is 420.
        left = [1] * 840
        self.assertIsNone(finite.find_witness(2, left, []))
        args = ("compare", "--compact", "--json", "--strands=2", "--left=" + " ".join(map(str, left)), "--right=")
        exact = cli(*args)
        self.assertEqual(exact.returncode, 0, exact.stderr)
        report = json.loads(exact.stdout)
        self.assertFalse(report["equivalent"])
        self.assertEqual(report["witness"]["schema"], "artin-witness-v1")
        self.assertEqual(cli(*args, "--max-letters=35").returncode, 3)
        equal = cli("compare", "--compact", "--strands=3", "--left=1 2 1", "--right=2 1 2", "--json")
        self.assertEqual(json.loads(equal.stdout), {"equivalent": True, "strands": 3})

    def test_expected_statement_precedes_expensive_replay(self):
        cert = str(ROOT / "examples" / "pure-commutator.json")
        for options in (("--expect-strands=3", "--expect-left=", "--expect-right="), ("--expect-left=",)):
            checked = cli("verify", cert, "--max-letters=1", *options)
            self.assertEqual(checked.returncode, 2, checked.stderr)
        checked = cli("verify", cert, "--max-letters=1", "--expect-strands=3",
                      "--expect-left=1 1 2 2 -1 -1 -2 -2", "--expect-right=")
        self.assertEqual(checked.returncode, 3, checked.stderr)
