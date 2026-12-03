import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest

from ledger import LedgerError, compare, verify


ROOT = Path(__file__).resolve().parent


def example(name):
    return json.loads((ROOT / "examples" / f"{name}.json").read_text())


def problem(expr, *tensors):
    return {"expression": expr, "operands": [{"shape": s, "values": v} for s, v in tensors]}


class LedgerTests(unittest.TestCase):
    def test_chain(self):
        cert = compare(example("chain"))
        self.assertEqual(cert["result"]["values"], list(range(54, 737, 62)))
        for key, expected in (("left", (540, 348, 180, 180, 249)), ("greedy", (54, 40, 2, 12, 71))):
            totals = cert["paths"][key]["totals"]
            self.assertEqual(tuple(totals[k] for k in ("multiply", "add", "peak_intermediate", "largest_result", "peak_live")), expected)
        self.assertEqual(cert["oracle"]["assignments"], 360)

    def test_three_users(self):
        cert = compare(example("shared"))
        self.assertEqual(cert["result"], {"axes": "", "shape": [], "values": [383]})
        for path in cert["paths"].values():
            first, second = path["steps"]
            self.assertEqual((first["remaining_users"], first["reduce"]), ({"i": ["A2"]}, ""))
            self.assertEqual((second["keep"], second["reduce"]), ("", "i"))

    def test_diagonal_trace(self):
        p = example("trace")
        self.assertEqual(compare(p)["result"]["values"], [15])
        p["expression"] = "ii->i"
        c = compare(p)
        self.assertEqual(c["result"]["values"], [1, 5, 9])
        totals = c["paths"]["left"]["totals"]
        self.assertEqual([totals[k] for k in ("multiply", "add", "peak_intermediate")], [0, 0, 0])

    def test_transpose(self):
        c = compare(example("transpose"))
        self.assertEqual(c["result"], {"axes": "ji", "shape": [3, 2], "values": [1, 4, 2, 5, 3, 6]})
        self.assertEqual(c["paths"]["left"]["steps"][0]["add"], 0)

    def test_scalar_exact(self):
        self.assertEqual(compare(example("scalar"))["result"]["values"], ["4/3", "1/24"])
        for p, expected in [(problem("->", ([], [-7])), -7),
                            (problem(",->", ([], [2]), ([], [-7])), -14),
                            (problem("i,i->", ([2], [2, 3]), ([2], [4, 5])), 23)]:
            self.assertEqual(compare(p)["result"]["values"], [expected])

    def test_outer_with_permuted_output(self):
        c = compare(problem("i,j->ji", ([2], [1, 2]), ([3], [3, 4, 5])))
        self.assertEqual(c["result"]["values"], [3, 6, 4, 8, 5, 10])

    def test_empty_domains(self):
        p = problem("ik,kj->ij", ([2, 0], []), ([0, 3], []))
        cert = compare(p)
        self.assertEqual(cert["result"]["values"], [0] * 6)
        step = cert["paths"]["left"]["steps"][0]
        self.assertEqual((step["terms_per_element"], step["multiply"], step["add"]), (0, 0, 0))
        p["expression"] = "ik,kj->ki"
        self.assertEqual(compare(p)["result"], {"axes": "ki", "shape": [0, 2], "values": []})

    def test_bad_input(self):
        for p, message in [
            (example("bad-shape"), "轴 i"), (problem("i,i->", ([1], [1]), ([2], [2, 3])), "轴 i"),
            (problem("i->j", ([2], [0, 0])), "输出轴 j"), (problem("i->ii", ([1], [0])), "不能重复"),
            (problem("ii", ([1, 1], [0])), "明确输出"), (problem("...i->i", ([1], [1])), "英文字母"),
            (problem("->", ([], [])), "需要 1"), (problem("i->", ([], [1])), "shape"),
            (problem("i,i->", ([1], [0])), "需要 2"), (problem("i->", ([-1], [])), "非负整数"),
            (problem("i->", ([True], [0])), "非负整数"), (problem("->", ([], [False])), "整数"),
            (problem("->", ([], [0.25])), "带引号"), (problem("->", ([], ["1/0"])), "有理数"),
            (problem("i,j->", ([501], [1]*501), ([501], [0]*501)), "枚举上限"),
        ]:
            with self.subTest(p=p["expression"]), self.assertRaisesRegex(LedgerError, message):
                compare(p)

    def test_bind_input_even_off_diagonal(self):
        p = example("trace")
        cert = compare(p)
        p["operands"][0]["values"][1] += 1
        self.assertEqual(compare(p)["result"], cert["result"])
        with self.assertRaisesRegex(LedgerError, "证书"):
            verify(p, cert)

    def test_certificate_cost_result_and_type_tampering(self):
        p = example("shared")
        c = compare(p)
        self.assertTrue(verify(p, json.loads(json.dumps(c))))
        for path, field, replacement in [
            (("result",), "values", [384]), (("paths", "greedy", "steps", 0), "add", False),
            (("paths", "left", "totals"), "peak_intermediate", 3),
            (("paths", "greedy", "steps", 0), "keep", ""),
        ]:
            modified = copy.deepcopy(c)
            target = modified
            for k in path:
                target = target[k]
            target[field] = replacement
            with self.assertRaises(LedgerError):
                verify(p, modified)

    def test_cli_pipe(self):
        cmd = [sys.executable, "-B", str(ROOT / "cli.py")]
        args = cmd + ["compare", "-", "--json"]
        completed = subprocess.run(args, input=json.dumps(example("shared")), text=True, capture_output=True, check=True)
        cert = json.loads(completed.stdout)
        self.assertEqual(cert["result"]["values"], [383])
        replay = cmd + ["verify", str(ROOT / "examples/shared.json"), "-"]
        self.assertIn("通过", subprocess.run(replay, input=completed.stdout, capture_output=True, text=True, check=True).stdout)
        bad = subprocess.run(args, input=json.dumps(example("bad-shape")), text=True, capture_output=True)
        self.assertEqual((bad.returncode, bad.stdout), (2, ""))
        self.assertIn("A0 的轴 i", bad.stderr)


if __name__ == "__main__":
    unittest.main()
