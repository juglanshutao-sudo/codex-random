from copy import deepcopy
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from machine import Machine, read_json
from solve import solve
from verify import verify

HERE = Path(__file__).resolve().parent


class PairFallbackTests(unittest.TestCase):
    def test_shortest_claim_separate_from_witness(self):
        machine = Machine.parse(read_json(HERE / "samples/cerny4.json"))
        limited = solve(machine, max_subsets=1, fallback=True)
        self.assertEqual(limited["status"], "limited")
        self.assertEqual(limited["stage"], "subsets")
        witness = limited["reset_witness"]
        self.assertLessEqual(witness["pair_lower_bound"], 9)
        self.assertGreaterEqual(len(witness["word"]), 9)
        self.assertEqual(verify(machine, limited)["claim"], "reset")
        bad = deepcopy(limited)
        bad["reset_witness"]["target"] = "not a state"
        with self.assertRaisesRegex(ValueError, "replay"):
            verify(machine, bad)
        bad = deepcopy(limited)
        bad["reset_witness"]["pair_lower_bound"] -= 1
        with self.assertRaisesRegex(ValueError, "pair lower bound"):
            verify(machine, bad)
        check = verify(machine, limited, limit=1)
        self.assertFalse(check["verified"])
        self.assertTrue(check["word_resets"])
        self.assertNotIn("reset_witness", solve(machine, max_subsets=1))
        self.assertNotIn("reset_witness", solve(machine, max_pair_work=1, fallback=True))

    def test_every_three_state_binary_machine(self):
        states = ("0", "1", "2")
        for cells in product(states, repeat=6):
            rows = {q: dict(zip(("x","y"), cells[2*i:2*i+2])) for i,q in enumerate(states)}
            machine = Machine(states, ("x","y"), rows)
            exact = solve(machine)
            bounded = solve(machine, max_subsets=1, fallback=True)
            if exact["status"] == "impossible":
                self.assertEqual(exact,bounded)
                continue
            witness = bounded["reset_witness"]
            self.assertLessEqual(witness["pair_lower_bound"],exact["length"])
            self.assertLessEqual(exact["length"],len(witness["word"]))
            self.assertTrue(verify(machine,bounded)["verified"])

    def test_cli_roundtrip(self):
        dfa = HERE / "samples/cerny4.json"
        with tempfile.TemporaryDirectory() as tmp:
            out = subprocess.run([sys.executable, "-B", HERE/"synchrony.py", "solve", dfa,
                                  "--max-subsets", "1", "--fallback", "--json"],capture_output=True)
            self.assertEqual(out.returncode,3,out.stderr)
            path = Path(tmp)/"bounded.json"
            path.write_bytes(out.stdout)
            check = subprocess.run([sys.executable, "-B", HERE/"synchrony.py", "verify", dfa, path],
                                   capture_output=True)
            self.assertEqual(check.returncode,0,check.stderr)
            self.assertEqual(json.loads(check.stdout)["claim"],"reset")
