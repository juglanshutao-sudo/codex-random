from copy import deepcopy
from io import StringIO
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from machine import Machine, read_json, unique_keys
from solve import solve
from verify import inverse_distance, verify

HERE = Path(__file__).resolve().parent


def dfa_example(name):
    return Machine.parse(read_json(HERE / "samples" / (name + ".json")))


def brute_transformations(table):
    """Enumerate full functions Q → Q, applying letters to each origin independently."""
    identity = tuple(range(len(table)))
    todo = [(identity, ())]
    seen = {identity}
    for transform, path in todo:
        if len(set(transform)) == 1:
            return list(path)
        for letter in range(len(table[0])):
            nxt = tuple(table[q][letter] for q in transform)
            if nxt not in seen:
                seen.add(nxt)
                todo.append((nxt, path + (str(letter),)))
    return None


class SynchronyTests(unittest.TestCase):
    def test_every_small_binary_machine(self):
        for n in (1, 2, 3):
            states = tuple(map(str, range(n)))
            alphabet = ("0", "1")
            for cells in product(range(n), repeat=2*n):
                table = [cells[i:i+2] for i in range(0, len(cells), 2)]
                rows = {q: dict(zip(alphabet, map(str, row))) for q, row in zip(states, table)}
                machine = Machine(states, alphabet, rows)
                expected = brute_transformations(table)
                result = solve(machine)
                self.assertEqual(result["status"], "impossible" if expected is None else "shortest", cells)
                if expected is not None:
                    self.assertEqual(result["word"], expected, cells)
                self.assertTrue(verify(machine, result)["verified"], cells)

    def test_cerny_thresholds(self):
        for n in range(2, 9):
            q = tuple(str(i) for i in range(n))
            rows = {q[i]: {"a": q[0] if i == n-1 else q[i], "b": q[(i+1) % n]} for i in range(n)}
            machine = Machine(q, ("a", "b"), rows)
            result = solve(machine)
            self.assertEqual(result["length"], (n-1)**2)
            self.assertTrue(verify(machine, result)["verified"])

    def test_budget_boundaries(self):
        machine = dfa_example("cerny4")
        self.assertIsNone(solve(machine, max_pair_work=17)["synchronizing"])
        exact = solve(machine, max_pair_work=18)
        cap = exact["subsets_stored"]
        self.assertEqual(solve(machine, cap), exact)
        bounded = solve(machine, cap-1)
        self.assertEqual(bounded["status"], "limited")
        self.assertTrue(bounded["synchronizing"])
        self.assertFalse(verify(machine, exact, 1)["verified"])

    def test_reject_initial_layer_before_allocation(self):
        class TooManyStates:
            def __len__(self):
                return 50000

            def __iter__(self):
                raise AssertionError("over-budget initial layer should never be traversed")

        machine = Machine(TooManyStates(), ("a",), {})
        self.assertIsNone(inverse_distance(machine, 1))

    def test_empty_alphabet(self):
        for labels, status in [(["q"], "shortest"), (["q","r"], "impossible")]:
            machine = Machine.parse({"states": labels, "alphabet": [], "transitions": {q:{} for q in labels}})
            result = solve(machine, 1, 1)
            self.assertEqual(result["status"], status)
            self.assertTrue(verify(machine, result)["verified"])

    def test_corrupt_results(self):
        machine = dfa_example("lanterns")
        result = solve(machine)
        self.assertTrue(verify(machine,result)["verified"])
        result["orbit"] = [result["pair"]]
        with self.assertRaisesRegex(ValueError, "not closed"):
            verify(machine,result)
        machine = dfa_example("cerny4")
        result = solve(machine)
        result["trace"][0] = []
        with self.assertRaisesRegex(ValueError, "replay"):
            verify(machine,result)
        result = solve(machine)
        result["word"].append("a")
        result["length"] += 1
        result["trace"].append(result["trace"][-1])
        with self.assertRaisesRegex(ValueError, "shortest length is 9"):
            verify(machine,result)

    def test_malformed_and_ambiguous_input(self):
        base = read_json(HERE / "samples" / "cerny4.json")
        bad = deepcopy(base)
        del bad["transitions"]["3"]["b"]
        with self.assertRaisesRegex(ValueError, "missing"):
            Machine.parse(bad)
        bad = deepcopy(base)
        bad["transitions"]["2"]["a"] = 3
        with self.assertRaisesRegex(ValueError,"unknown target"):
            Machine.parse(bad)
        for field in ("states","alphabet"):
            bad = deepcopy(base)
            bad[field] += [bad[field][0]]
            with self.assertRaisesRegex(ValueError,"duplicate label"):
                Machine.parse(bad)
        with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
            json.load(StringIO('{"x":"1","x":"2"}'), object_pairs_hook=unique_keys)

    def test_cli_roundtrip_and_limits(self):
        def run(*args):
            return subprocess.run([sys.executable,"-B", HERE/"synchrony.py", *args], capture_output=True,text=True)
        with tempfile.TemporaryDirectory() as tmp:
            saved = Path(tmp)/"report.json"
            for name in ("cerny4", "lanterns"):
                dfa = HERE/"samples"/(name+".json")
                output = run("solve",dfa,"--json")
                self.assertEqual(output.returncode, 0, output.stderr)
                saved.write_text(output.stdout)
                check = run("verify",dfa,saved)
                self.assertEqual(check.returncode, 0, check.stderr)
                self.assertTrue(json.loads(check.stdout)["verified"])
            bounded = run("solve",HERE/"samples/cerny4.json","--json","--max-subsets","2")
            self.assertEqual(bounded.returncode,3)
            self.assertEqual(json.loads(bounded.stdout)["stage"],"subsets")
            bad = run("solve",saved)
            self.assertEqual(bad.returncode,2)
            self.assertFalse(bad.stdout)


if __name__ == "__main__":
    unittest.main()
