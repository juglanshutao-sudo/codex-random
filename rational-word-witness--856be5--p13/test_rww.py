import copy
import itertools
import json
import random
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

from compare import compare
from model import Invalid, Meter, Pair
from verify import verify

ROOT = Path(__file__).resolve().parent


def example(name):
    return json.loads((ROOT / "examples" / (name + ".json")).read_text())


def path_value(machine, word):
    """Independent oracle: enumerate all state paths and sum their signed weights."""
    states = range(len(machine.initial))
    total = Fraction(0)
    for path in itertools.product(states, repeat=len(word) + 1):
        weight = machine.initial[path[0]] * machine.final[path[-1]]
        for index, symbol in enumerate(word):
            weight *= machine.transitions[symbol][path[index]][path[index + 1]]
        total += weight
    return total


def compare_ok(pair):
    proof = compare(pair, Meter())
    verified = verify(pair, proof, Meter())
    assert verified["claim"] == proof["status"]
    return proof


class ProofChecks(unittest.TestCase):
    def test_basis_change_and_signed_cancellation(self):
        for name in ("account-equivalent", "cancel"):
            with self.subTest(name):
                pair = Pair(example(name))
                self.assertEqual(compare_ok(pair)["status"], "equivalent")

    def test_account_replacement_trace(self):
        pair = Pair(example("account-regression"))
        result = compare_ok(pair)
        self.assertEqual(result["word"], ["deposit", "tick"])
        replay = result["evaluation"]
        self.assertEqual((replay["left_value"], replay["right_value"]), ("3/4", "1"))
        self.assertEqual(replay["trace"][1]["right"], ["3/2", "5/2"])

    def test_hand_checked_bound_empty_and_order(self):
        for name, word, diff in (("fourth-difference", ["t"] * 4, "24"),
                                 ("empty-witness", [], "3/2"), ("first-token", ["z"], "1")):
            with self.subTest(name):
                result = compare_ok(Pair(example(name)))
                self.assertEqual((result["word"], result["evaluation"]["difference"]), (word, diff))

    def test_zero_initial_and_empty_alphabet(self):
        data = example("empty-witness")
        for name in ("left", "right"):
            data[name]["initial"] = [0]
        pair = Pair(data)
        self.assertEqual(compare_ok(pair)["basis"], [])
        data["left"]["initial"] = ["1/4"]
        data["right"]["initial"] = [1]
        self.assertEqual(len(compare_ok(Pair(data))["basis"]), 1)

    def test_mutated_proofs(self):
        data = example("account-equivalent")
        pair = Pair(data)
        proof = compare_ok(pair)
        for path in (("initial_coordinates", 0), ("closure", "deposit", 0, 0),
                     ("basis", 1, "row", 0), ("basis", 1, "prefix", 0)):
            altered = copy.deepcopy(proof)
            parent = altered
            for component in path[:-1]:
                parent = parent[component]
            parent[path[-1]] = "fee" if path[-2] == "prefix" else "99"
            with self.subTest(path), self.assertRaises(Invalid):
                verify(pair, altered, Meter())
        with self.assertRaisesRegex(Invalid, "another model"):
            verify(Pair(example("account-regression")), proof, Meter())

    def test_witness_minimality_order_and_trace(self):
        pair = Pair(example("first-token"))
        proof = compare_ok(pair)
        for word, message in ((["z","z"], "shorter"), (["a"], "earlier")):
            altered = dict(proof, word=word, evaluation=pair.evaluation(word, Meter()))
            with self.assertRaisesRegex(Invalid, message):
                verify(pair, altered, Meter())
        proof["evaluation"]["trace"][0]["left"][0] = "0"
        with self.assertRaisesRegex(Invalid, "trace"):
            verify(pair, proof, Meter())

    def test_seeded_path_oracle(self):
        rng = random.Random(130856)
        alphabet = ["y", "x"]
        samples = [0, 0, 1, -1, "1/2", "-2/3"]
        def generate(dim):
            def row():
                return rng.choices(samples, k=dim)
            return {"initial": row(), "final": row(), "transitions":
                    {a: [row() for _ in range(dim)] for a in alphabet}}

        for trial in range(72):
            left = generate(1 + trial % 2)
            right = generate(1 + (trial // 2) % 2)
            if trial % 4 == 0:
                right = copy.deepcopy(left)
            elif trial % 4 == 3:
                right["initial"] = left["initial"][:]
                right["final"] = left["final"][:]
            pair = Pair(dict(alphabet=alphabet, left=left, right=right))
            expected = None
            for n in range(pair.width):
                for word in itertools.product(alphabet, repeat=n):
                    lv, rv = (path_value(machine, word) for machine in (pair.left, pair.right))
                    actual = pair.evaluation(list(word), Meter())
                    self.assertEqual((str(lv), str(rv)), (actual["left_value"], actual["right_value"]))
                    if expected is None and lv != rv:
                        expected = list(word)
            with self.subTest(trial):
                proof = compare_ok(pair)
                self.assertEqual(proof.get("word"), expected)
                self.assertEqual(proof["status"], "equivalent" if expected is None else "different")

    def test_invalid_shapes_token_and_weight(self):
        for key, value in (("initial", []), ("final", [1]), ("initial", [True, 1]),
                           ("final", [0.25, 0]), ("transitions", {})):
            raw = example("account-equivalent")
            raw["left"][key] = value
            with self.subTest(key=key, value=value), self.assertRaises(Invalid):
                Pair(raw)
        with self.assertRaises(Invalid):
            Pair(example("invalid-denominator"))
        pair = Pair(example("first-token"))
        with self.assertRaises(Invalid):
            pair.evaluation(["unknown"], Meter())


class CommandLine(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "rww.py"), *map(str, args)],
                              cwd=ROOT, capture_output=True, text=True)

    def test_exchange_from_files(self):
        for name in ("account-equivalent", "account-regression"):
            model = ROOT / "examples" / (name + ".json")
            out = self.run_cli("compare", model)
            self.assertEqual(out.returncode, 0, out.stderr)
            with tempfile.TemporaryDirectory() as directory:
                dest = Path(directory) / "claim.json"
                dest.write_text(out.stdout)
                result = self.run_cli("verify", model, dest)
                self.assertEqual(json.loads(result.stdout)["status"], "verified")
                self.assertEqual(result.returncode, 0)
                dest.write_text("{}")
                self.assertEqual(self.run_cli("verify", model, dest).returncode, 2)

    def test_errors_and_budget(self):
        model = ROOT / "examples" / "account-regression.json"
        for args, code, status in ((("compare", model, "--work", 1), 3, "inconclusive"),
                                   (("compare", "examples/invalid-denominator.json"), 2, "invalid_input"),
                                   (("evaluate", model, '["lost"]'), 2, "invalid_input")):
            out = self.run_cli(*args)
            self.assertEqual((out.returncode, json.loads(out.stdout)["status"]), (code, status))

    def test_exact_numeric_limit(self):
        data = example("first-token")
        data["left"]["transitions"]["z"][0][0] = 2**500
        with tempfile.TemporaryDirectory() as directory:
            model = Path(directory) / "large.json"
            model.write_text(json.dumps(data))
            out = self.run_cli("evaluate", model, json.dumps(["z"] * 5))
            self.assertEqual((out.returncode, json.loads(out.stdout)["status"]), (3, "inconclusive"))


if __name__ == "__main__":
    unittest.main()
