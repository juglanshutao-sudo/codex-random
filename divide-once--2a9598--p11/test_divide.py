import copy
import itertools
import json
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

from allocation import allocate, at_step, validate
from divide import read, replay

ROOT = Path(__file__).resolve().parent


def profile(a, b):
    return {"title": "边界", "parties": ["甲", "乙"],
            "items": [{"name": str(i), "points": [x, y]}
                      for i, (x, y) in enumerate(zip(a, b))]}


def best_equal_score(a, b):
    # 等值截面为 sum((ai+bi)*xi)=100 的单位立方体切面。
    # 线性目标在顶点取最大值。顶点至多一个坐标非整数。
    best = -1
    for pivot in range(len(a)):
        weight = a[pivot] + b[pivot]
        if not weight:
            continue
        rest = [i for i in range(len(a)) if i != pivot]
        for mask in itertools.product(range(2), repeat=len(rest)):
            residual = 100 - sum(x * (a[i] + b[i]) for i, x in zip(rest, mask))
            if 0 <= residual <= weight:
                x = Fraction(residual, weight)
                best = max(best, a[pivot] * x + sum(a[i]*s for i, s in zip(rest, mask)))
    return best


class Division(unittest.TestCase):
    def test_nyu_three_and_all_step_ledgers(self):
        deed = allocate(read(ROOT / "examples/nyu.json"))
        self.assertEqual(deed["start"], ["73", "61"])
        self.assertEqual([(m["name"], m["part"]) for m in deed["moves"]], [("A", "1"), ("B", "1/101")])
        self.assertEqual(at_step(deed, 0)["values"], [["73", "27"], ["39", "61"]])
        self.assertEqual(at_step(deed, 1)["values"], [["67", "33"], ["34", "66"]])
        self.assertEqual(at_step(deed, 2), deed["final"])
        self.assertEqual(deed["final"]["values"], [["6700/101", "3400/101"], ["3400/101", "6700/101"]])

    def test_nyu_retirement(self):
        deed = allocate(read(ROOT / "examples/retirement.json"))
        self.assertEqual(deed["initial"][3]["owner"], 1)
        self.assertEqual(deed["moves"][0]["part"], "1/6")
        self.assertEqual(deed["final"]["values"][0][0], "170/3")

    def test_zero_points(self):
        deed = allocate(profile([0, 100, 0], [0, 0, 100]))
        self.assertEqual(deed["initial"][0], {"name": "0", "owner": 0, "rule": "zero"})
        self.assertEqual(deed["moves"], [])
        self.assertEqual(deed["start"], ["100", "100"])
        other = allocate(profile([5, 70, 25], [0, 34, 66]))
        self.assertEqual(other["queue"], [{"name": "1", "ratio": "35/17"}, {"name": "0", "ratio": "∞"}])

    def test_positive_ties_identical_and_single_item(self):
        self.assertEqual(allocate(profile([100], [100]))["moves"][0]["part"], "1/2")
        self.assertEqual(allocate(profile([50, 50], [50, 50]))["moves"], [])
        deed = allocate(profile([6, 12, 60, 22], [5, 10, 28, 57]))
        self.assertEqual([r["name"] for r in deed["queue"]], ["0", "1", "2"])
        self.assertEqual([m["part"] for m in deed["moves"]], ["1", "5/11"])

    def test_exactly_whole_and_reverse_donor(self):
        deed = allocate(profile([5, 34, 61], [6, 66, 28]))
        self.assertEqual(deed["donor"], 1)
        self.assertEqual([m["part"] for m in deed["moves"]], ["1"])
        self.assertEqual(deed["final"]["values"], [["66", "34"], ["34", "66"]])

    def test_independent_vertex_oracle_on_441_pairs(self):
        vectors = [(a, b, 100-a-b) for a in range(0, 101, 20) for b in range(0, 101-a, 20)]
        for a, b in itertools.product(vectors, repeat=2):
            with self.subTest(a=a, b=b):
                deed = allocate(profile(a, b))
                rows = deed["final"]["items"]
                shares = [list(map(Fraction, row["shares"])) for row in rows]
                self.assertTrue(all(x+y == 1 and min(x, y) >= 0 for x, y in shares))
                self.assertLessEqual(sum(0 < x < 1 for x, _ in shares), 1)
                left = sum(v*x for v, (x, _) in zip(a, shares))
                right = sum(v*y for v, (_, y) in zip(b, shares))
                self.assertEqual(left, right)
                self.assertGreaterEqual(left, 50)
                self.assertEqual(left, best_equal_score(a, b))
                self.assertEqual(at_step(deed, len(deed["moves"])), deed["final"])

    def test_tampered_deed_original_quote_and_type(self):
        case = read(ROOT / "examples/nyu.json")
        for key in ("queue", "moves", "final"):
            deed = allocate(case)
            deed[key] = []
            with self.assertRaisesRegex(ValueError, key):
                replay(deed)
        deed = allocate(case)
        deed["initial"][0]["owner"] = False
        with self.assertRaisesRegex(ValueError, "initial"):
            replay(deed)
        changed = copy.deepcopy(case)
        changed["items"][0]["points"][0] += 1
        changed["items"][1]["points"][0] -= 1
        with self.assertRaisesRegex(ValueError, "原始报价"):
            replay(allocate(changed), case)

    def test_invalid_points_names_and_unsupported_fields(self):
        for case in [profile([0], [100]), profile([-1,101], [60,40]),
                     profile([True, 99], [20,80]), profile([100.0], [100])]:
            with self.assertRaises(ValueError):
                validate(case)
        case = profile([100], [100])
        case["items"][0]["divisible"] = False
        with self.assertRaisesRegex(ValueError, "只含"):
            validate(case)
        case = profile([50, 50], [7, 93])
        case["items"][1]["name"] = case["items"][0]["name"]
        with self.assertRaisesRegex(ValueError, "重名"):
            validate(case)

    def test_cli_roundtrip_shift_errors_and_existing_files(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            def run(*args):
                return subprocess.run([sys.executable, "-B", str(ROOT / "divide.py"), *args],
                                      cwd=tmp, capture_output=True, text=True)
            self.assertEqual(run("sample", "source.json").returncode, 0)
            self.assertEqual(run("shift", "source.json", "Bob", "B", "A", "5", "--out", "new.json").returncode, 0)
            self.assertEqual(run("solve", "new.json", "--out", "deed.json").returncode, 0)
            check = run("replay", "deed.json", "--step", "0", "--against", "new.json")
            self.assertEqual(check.returncode, 0, check.stderr)
            self.assertIn("第 0 步账面", check.stdout)
            self.assertEqual(run("replay", "deed.json", "--against", "source.json").returncode, 2)
            self.assertEqual(run("replay", "deed.json", "--step", "-1").returncode, 2)
            self.assertEqual(run("shift", "source.json", "Bob", "B", "A", "68", "--out", "bad.json").returncode, 2)
            self.assertFalse((Path(tmp) / "bad.json").exists())
            before = (Path(tmp) / "new.json").read_bytes()
            self.assertEqual(run("sample", "new.json").returncode, 2)
            self.assertEqual((Path(tmp) / "new.json").read_bytes(), before)
            (Path(tmp) / "dupe.json").write_text('{"title":"1","title":"2"}', encoding="utf-8")
            self.assertIn("字段重复", run("solve", "dupe.json").stderr)


if __name__ == "__main__":
    unittest.main()
