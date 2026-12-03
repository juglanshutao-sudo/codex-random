import copy
import unittest
from fractions import Fraction
from pathlib import Path

from allocation import allocate
from divide import check_comparison, comparison_record, read
from scenarios import compare

ROOT = Path(__file__).resolve().parent


def swap(case):
    case = copy.deepcopy(case)
    case["parties"].reverse()
    case["items"].reverse()
    for item in case["items"]:
        item["points"].reverse()
    return case


class Comparison(unittest.TestCase):
    def setUp(self):
        self.a = allocate(read(ROOT / "examples/nyu.json"))
        self.b = allocate(read(ROOT / "examples/revised.json"))
        self.external = read(ROOT / "examples/outside.json")

    def test_same_allocation_different_valuation(self):
        result = compare(self.a, self.b, self.external)
        old, new, other = result["assessments"]
        self.assertEqual(old["after"], [["517/8", "283/8"], ["139/4", "261/4"]])
        self.assertEqual(old["delta"][0][0], "-1383/808")
        self.assertEqual(new["after"][0][0], "261/4")
        self.assertEqual(other["after"][0][0], "285/4")
        self.assertEqual(result["shares"][1]["after"], ["7/8", "1/8"])
        for account in result["assessments"]:
            for stage in ("before", "after"):
                for i in range(2):
                    for j in range(2):
                        self.assertEqual(Fraction(account[stage][i][j]),
                            sum(Fraction(item[stage][i][j]) for item in account["contributions"]))

    def test_reorder_parties_items_and_reverse_direction(self):
        normal = compare(self.a, self.b, self.external)
        flipped = compare(self.a, allocate(swap(self.b["case"])), swap(self.external))
        self.assertEqual(normal, flipped)
        backwards = compare(self.b, self.a, self.external)
        for i in range(2):
            for j in range(2):
                a = normal["assessments"][2]["delta"][i][j]
                b = backwards["assessments"][2]["delta"][i][j]
                self.assertEqual(Fraction(a), -Fraction(b))

    def test_reorder_tie_is_input_to_solver(self):
        case = {"title": "同价", "parties": ["甲", "乙"],
                "items": [{"name": item, "points": [50, 50]} for item in ("一", "二")]}
        reordered = copy.deepcopy(case)
        reordered["items"].reverse()
        rows = compare(allocate(case), allocate(reordered))["shares"]
        self.assertEqual(rows[0], {"name": "一", "before": ["1", "0"], "after": ["0", "1"]})

    def test_renamed_or_added_asset_and_renamed_party(self):
        for where in ("party", "name", "extra"):
            case = copy.deepcopy(self.a["case"])
            if where == "party":
                case["parties"][1] = "另一人"
            elif where == "name":
                case["items"][1]["name"] = "另一件"
            else:
                case["items"].append({"name": "多余物", "points": [0, 0]})
            with self.assertRaisesRegex(ValueError, "不匹配"):
                compare(self.a, allocate(case))
            with self.assertRaisesRegex(ValueError, "不匹配"):
                compare(self.a, self.b, case)

    def test_reopen_and_tamper_external_report(self):
        record = comparison_record(self.a, self.b, self.external)
        self.assertEqual(check_comparison(record), record)
        record["result"]["assessments"][2]["after"][0][0] = "57"
        with self.assertRaisesRegex(ValueError, "不一致"):
            check_comparison(record)


def optimal_vertices(left, right):
    """枚举立方体边与等值平面的交点，返回所有最优顶点；不使用 AW 排序或移交。"""
    from itertools import product
    scores = {}
    n = len(left)
    for pivot in range(n):
        fixed = [i for i in range(n) if i != pivot]
        weight = left[pivot] + right[pivot]
        if not weight:
            continue
        for mask in product((0, 1), repeat=n-1):
            shares = [0] * n
            for i, value in zip(fixed, mask):
                shares[i] = value
            remaining = 100 - sum((left[i]+right[i])*shares[i] for i in fixed)
            if 0 <= remaining <= weight:
                shares[pivot] = Fraction(remaining, weight)
                scores[tuple(shares)] = sum(l*x for l, x in zip(left, shares))
    highest = max(scores.values())
    return {key for key, value in scores.items() if value == highest}


class Sensitivity(unittest.TestCase):
    def test_curve_against_independent_equality_vertices(self):
        from itertools import permutations
        from scenarios import scan
        basis = read(ROOT / "examples/outside.json")
        case = read(ROOT / "examples/nyu.json")
        original = copy.deepcopy(case)
        # 外部估值的行、列与原始报价次序不同。
        external_left, external_right = (10, 70, 20), (20, 30, 50)
        count = 0
        for p in (0, 1):
            for f, t in permutations(range(3), 2):
                names = [i["name"] for i in case["items"]]
                limit = min(8, case["items"][f]["points"][p])
                result = scan(case, case["parties"][p], names[f], names[t], limit, "62.5", basis)
                for k, row in enumerate(result["rows"]):
                    reported = [[item["points"][i] for item in case["items"]] for i in range(2)]
                    reported[p][f] -= k
                    reported[p][t] += k
                    shares = tuple(Fraction(pair[0]) for pair in row["shares"])
                    self.assertIn(shares, optimal_vertices(*reported))
                    for j, values in enumerate((external_left, external_right)):
                        left = sum(v*x for v, x in zip(values, shares))
                        self.assertEqual(row["matrix"][j], [str(left), str(100-left)])
                    self.assertEqual(row["meets_floor"], Fraction(row["matrix"][p][p]) >= Fraction(125, 2))
                    count += 1
        self.assertEqual(case, original)
        self.assertEqual(count, 98)

    def test_nonmonotone_disjoint_ranges_and_inclusive_floor(self):
        from scenarios import scan
        from test_divide import profile
        case = profile([75, 23, 2], [7, 87, 6])
        result = scan(case, "甲", "0", "1", 9, "80")
        self.assertEqual(result["qualifying_ranges"], [[5, 5], [8, 9]])
        self.assertEqual(result["rows"][5]["matrix"][0][0], "80")
        nyu = scan(read(ROOT / "examples/nyu.json"), "Bob", "B", "A", 8, "67")
        self.assertEqual(nyu["qualifying_ranges"], [[1, 3]])
        self.assertEqual(nyu["first_ownership_change"], 1)
        self.assertEqual(nyu["max"], {"score": "475/7", "first_shift": 3})

    def test_zero_available_default_floor_and_rejected_options(self):
        from scenarios import scan
        from test_divide import profile
        case = profile([0, 100], [100, 0])
        plain = scan(case, "甲", "0", "1")
        self.assertEqual(plain["qualifying_ranges"], [[0, 0]])
        self.assertEqual(plain["floor"], "100")
        self.assertIsNone(plain["first_ownership_change"])
        for floor in ("1/0", "101", "-1", "xx"):
            with self.assertRaises(ValueError):
                scan(case, "甲", "0", "1", 0, floor)
        for limit in (-1, 1, True):
            with self.assertRaises(ValueError):
                scan(case, "甲", "0", "1", limit=limit)

    def test_saved_report_cli_workflow_and_tampering(self):
        import contextlib
        import io
        import json
        import tempfile
        from divide import main
        with tempfile.TemporaryDirectory(dir=ROOT) as directory:
            path = str(Path(directory) / "curve.json")
            def run(*args):
                out, err = io.StringIO(), io.StringIO()
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                    code = main([str(x) for x in args])
                return code, out.getvalue(), err.getvalue()
            args = ["scan", ROOT / "examples/nyu.json", "Bob", "B", "A", "--limit", "8",
                    "--floor", "67", "--basis", ROOT / "examples/outside.json", "--out", path]
            self.assertEqual(run(*args)[0], 0)
            code, out, err = run("report", path, "--point", "5")
            self.assertEqual(code, 0, err)
            self.assertIn("285/4", out)
            self.assertIn("7/8 : 1/8", out)
            self.assertEqual(run("report", path, "--point", "9")[0], 2)
            record = read(path)
            record["result"]["rows"][5]["matrix"][0][0] = "14"
            Path(path).write_text(json.dumps(record))
            self.assertIn("不一致", run("report", path)[2])
            record["request"]["source"] = []
            Path(path).write_text(json.dumps(record))
            self.assertEqual(run("report", path)[0], 2)
