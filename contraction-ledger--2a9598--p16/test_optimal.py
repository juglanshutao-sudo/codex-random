import copy
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import unittest

from ledger import LedgerError, compare, optimize, verify
from test_ledger import example, problem

ROOT = Path(__file__).resolve().parent


class OptimalTests(unittest.TestCase):
    def test_budget_and_greedy_counterexample(self):
        p = example("budget")
        greedy = compare(p)["paths"]["greedy"]["totals"]
        self.assertEqual(greedy["multiply"] + greedy["add"], 328)
        for cap, pair in ((None, (260, 20)), (20, (260, 20)), (19, (328, 16)), (16, (328, 16))):
            c = optimize(p, max_intermediate=cap)
            self.assertEqual((c["optimizer"]["operations"], c["optimizer"]["peak_intermediate"]), pair)
            self.assertTrue(verify(p, c))
            self.assertEqual(c["result"], compare(p)["result"])
        with self.assertRaisesRegex(LedgerError, "没有可执行"):
            optimize(p, max_intermediate=15)

    def test_all_subsets_and_determinism(self):
        p = problem("," * 9 + "->", *[([], [2])] * 10)
        c = optimize(p)
        self.assertEqual(c["result"]["values"], [1024])
        self.assertEqual((c["optimizer"]["reachable_subsets"], c["optimizer"]["candidate_splits"]),
                         (1023, (3**10 - 2 * 2**10 + 1) // 2))
        self.assertEqual(c["optimizer"], optimize(p)["optimizer"])

    def test_limit_and_budget_type(self):
        with self.assertRaisesRegex(LedgerError, "10"):
            optimize(problem("," * 10 + "->", *[([], [0])] * 11))
        for cap in (-1, False, "15", 1.5):
            with self.assertRaisesRegex(LedgerError, "非负整数"):
                optimize(example("shared"), max_intermediate=cap)

    def test_unary_hyperedge_zero_and_scalar(self):
        for p in (example("trace"), example("transpose"), example("scalar"), example("shared"),
                  problem("i,i,i->", ([0], []), ([0], []), ([0], [])),
                  problem("iij,k,jk->ik", ([1,1,2], [2,3]), ([2], [4,5]), ([2,2], [1,2,3,4]))):
            with self.subTest(expr=p["expression"]):
                c = optimize(p)
                self.assertEqual(c["result"], compare(p)["result"])
                self.assertTrue(verify(p, c))
        self.assertEqual(optimize(example("trace"), max_intermediate=0)["optimizer"]["operations"], 2)

    def test_new_and_historic_cli_verification(self):
        cmd = [sys.executable, "-B", str(ROOT / "cli.py")]
        p = str(ROOT / "examples/budget.json")
        output = subprocess.check_output([*cmd, "optimize", p, "--max-intermediate", "16", "--json"], text=True)
        checked = subprocess.run([*cmd, "verify", p, "-"], input=output, capture_output=True, text=True)
        self.assertEqual(checked.returncode, 0)
        self.assertTrue(verify(example("chain"), json.loads((ROOT / "evidence/chain-certificate.json").read_text())))

    def test_original_large_number_format(self):
        # Frozen-format V1 example with a 701-digit JSON number in both input and result.
        v = 10**700
        p = problem("->", ([], [v]))
        c = compare(p)
        self.assertEqual(c["result"]["values"], [str(Decimal(v))])
        old = copy.deepcopy(c)
        old["result"]["values"] = [v]
        text = json.dumps(p, sort_keys=True, separators=(",", ":"))
        old["input_sha256"] = sha256(text.encode()).hexdigest()
        self.assertTrue(verify(p, old))

    def test_wide_result_reusable_as_input(self):
        digits = "1" + "0" * 4480
        for value in (digits, "1/" + digits):
            p = problem("->", ([], [value]))
            self.assertEqual(optimize(p)["result"]["values"], [value])
            self.assertTrue(verify(p, optimize(p)))

    def test_constraints_and_claim_tampering(self):
        p = example("budget")
        c = optimize(p, max_intermediate=16)
        for field, replacement in (("max_intermediate", 20), ("tree", [0,[1,2]]),
                                   ("operations", 260), ("reachable_subsets", -1)):
            changed = copy.deepcopy(c)
            changed["optimizer"][field] = replacement
            with self.assertRaises(LedgerError):
                verify(p, changed)
        for schema in ("contraction-ledger/3", None):
            with self.assertRaisesRegex(LedgerError, "未知"):
                verify(p, {**c, "schema": schema})
