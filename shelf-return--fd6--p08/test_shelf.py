import copy
import csv
import io
import itertools
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest
from collections import deque

from shelfcore import Book, check_plan, compare_rescan, filing_key, make_plan
from shelf import load_scan


HERE = Path(__file__).resolve().parent


def run(*args, stdin=""):
    return subprocess.run([sys.executable, str(HERE / "shelf.py"), *args],
                          input=stdin, capture_output=True, encoding="utf-8", cwd=HERE)


def ranked(keys):
    return [Book(f"B{i}", f"QA{k}.A7", i+2, None, (k,)) for i, k in enumerate(keys)]


def list_replay(books, plan):
    shelf = [b.barcode for b in books]
    for move in plan["moves"]:
        shelf.remove(move["barcode"])
        before = move["before"]
        shelf.insert(len(shelf) if before is None else shelf.index(before), move["barcode"])
    return shelf


def distances(size):
    """Brute physical operation graph: edges remove a book and insert it in any slot."""
    origin = tuple(range(size))
    distance = {origin: 0}
    queue = deque([origin])
    while queue:
        state = queue.popleft()
        for old in range(size):
            rest = state[:old] + state[old+1:]
            for new in range(size):
                neighbour = rest[:new] + (state[old],) + rest[new:]
                if neighbour not in distance:
                    distance[neighbour] = distance[state] + 1
                    queue.append(neighbour)
    return distance


class Filing(unittest.TestCase):
    def test_yale_cutter_and_dates(self):
        labels = ["TR647.W" + c for c in ["4", "44", "45", "453", "5"]]
        labels += ["TR647.W5 1901", "TR647.W5 2002"]
        self.assertEqual(sorted(map(filing_key, reversed(labels))), list(map(filing_key, labels)))

    def test_second_cutter_and_split_components(self):
        labels = ["PN98.D43 Z54", "PN98.D43 Z55", "PN98.D48 E54", "PN98.D48 W45", "PN98.E36 R67", "PN98.E4 D54"]
        self.assertEqual(sorted(map(filing_key, reversed(labels))), list(map(filing_key, labels)))
        self.assertEqual(filing_key(" QA\r\n76\n.3155\n.B\n45\nM\n64 2005 "), filing_key("QA76.3155.B45M64 2005"))

    def test_oclc_documented_extended_class(self):
        labels = ["QA76.315 .B45", "QA76.3155 .B45", "QA76.316 .B45"]
        self.assertEqual(sorted(map(filing_key, reversed(labels))), list(map(filing_key, labels)))

    def test_whole_numbers_and_exact_fraction(self):
        self.assertLess(filing_key("QA9.A2"), filing_key("QA100.A2"))
        self.assertLess(filing_key("B100.A2"), filing_key("BX1.A2"))
        prefix = "8" * 5000
        self.assertLess(filing_key(f"QA2.{prefix}1.A2"), filing_key(f"QA2.{prefix}2.A2"))
        self.assertLess(filing_key(f"QA2.A{prefix}1"), filing_key(f"QA2.A{prefix}2"))
        self.assertEqual(filing_key("QA002.30 .B450"), filing_key("QA2.3.B45"))

    def test_unsupported_labels(self):
        for label in ["QA4", "QA4.A", "QA4 .A8 1992b", "QA.4 .A3", "QA4..A3", "QA4 .A3 v.2",
                      "QA4 .A3 c.3", "QA4 .Aa9", "Q10000.C4", "B4.A6 Suppl.", "REF QA2.A3",
                      "qa1.a2", "W10.A6", "QA4.A3 92nd", "QA4.A3\x1b", "", "ＱＡ4.Ａ3"]:
            with self.subTest(label=label), self.assertRaises(ValueError):
                filing_key(label)


class Motion(unittest.TestCase):
    def test_all_720_six_book_permutations_against_graph_distance(self):
        for perm, optimum in distances(6).items():
            books = ranked(perm)
            plan = make_plan(books)
            self.assertEqual(plan["minimum_moves"], optimum, perm)
            self.assertEqual(list_replay(books, plan), check_plan(books, plan))
            self.assertEqual(plan["target"], [f"B{perm.index(i)}" for i in range(6)])

    def test_all_small_tied_shelves_with_exhaustive_subsequences(self):
        for n in range(7):
            for keys in itertools.product(range(3), repeat=n):
                lengths = [len(s) for k in range(n+1) for s in itertools.combinations(keys, k)
                           if list(s) == sorted(s)]
                books = ranked(keys)
                plan = make_plan(books)
                self.assertEqual(plan["minimum_moves"], n-max(lengths))
                expected = sorted(range(n), key=keys.__getitem__)
                self.assertEqual(list_replay(books, plan), [f"B{i}" for i in expected])

    def test_single_displacement_and_adjacent_swap(self):
        for values in [(9, 1, 2, 3, 4, 5, 6, 7, 8), (1, 3, 2, 4)]:
            plan = make_plan(ranked(values))
            self.assertEqual(plan["minimum_moves"], 1)
        self.assertIsNone(make_plan(ranked((9, 1, 2, 3)))["moves"][0]["before"])

    def test_tampering_with_plan_is_detected(self):
        books = ranked((4, 1, 2, 3))
        valid = make_plan(books)
        for update in [dict(anchors=[]), dict(minimum_moves=True), dict(moves=[]),
                       dict(moves=[dict(barcode="B0", before="B1")]), dict(moves=[dict(barcode="B0", before="B0")]),
                       dict(moves=[dict(barcode="X", before=None)]), dict(moves=[dict(barcode=[], before=None)]),
                       dict(target=[]), dict(format="other"), dict(scan=[])]:
            with self.subTest(update=update), self.assertRaises(ValueError):
                check_plan(books, valid | update)
        changed = copy.deepcopy(valid)
        changed["scan"][0]["scan_line"] = True
        with self.assertRaises(ValueError):
            check_plan(books, changed)


class Workflow(unittest.TestCase):
    def test_demo_plan_replays_to_stable_csv(self):
        result = run("plan", "--json", "examples/cart.csv")
        self.assertEqual(result.returncode, 0, result.stderr)
        plan = json.loads(result.stdout)
        self.assertEqual(plan["minimum_moves"], 3)
        replay = run("replay", "examples/cart.csv", "-", stdin=result.stdout)
        self.assertEqual(replay.returncode, 0, replay.stderr)
        rows = list(csv.DictReader(io.StringIO(replay.stdout)))
        self.assertEqual([r["barcode"] for r in rows], plan["target"])
        self.assertIn("\n", next(r["call_number"] for r in rows if r["barcode"] == "D-102"))
        second = run("plan", "-", stdin=replay.stdout)
        self.assertIn("0 minimum relocations", second.stdout)

    def test_scanner_catalog_join_records_evidence(self):
        option = ["examples/scanner.csv", "--catalog", "examples/catalog.csv"]
        result = run("plan", "--json", *option)
        self.assertEqual(result.returncode, 0, result.stderr)
        plan = json.loads(result.stdout)
        first = plan["scan"][0]
        self.assertEqual((first["barcode"], first["scan_line"], first["catalog_line"]), ("D-032", 2, 5))
        replay = run("replay", *option, "-", stdin=result.stdout)
        self.assertEqual(replay.returncode, 0, replay.stderr)
        self.assertEqual(plan["target"], make_plan(load_scan(HERE / "examples/cart.csv", None))["target"])

    def test_rejects_stale_scan_and_duplicate_json_fields(self):
        saved = run("plan", "examples/cart.csv", "--json").stdout
        mismatch = run("replay", "examples/scanner.csv", "--catalog", "examples/catalog.csv", "-", stdin=saved)
        self.assertEqual(mismatch.returncode, 2)
        self.assertEqual(mismatch.stdout, "")
        bad = run("replay", "examples/cart.csv", "-", stdin='{"moves": [], "moves": []}')
        self.assertIn("duplicate JSON field", bad.stderr)

    def test_rejects_unknown_label_and_ids_with_lines(self):
        failed = run("plan", "examples/blocked.csv", "--json")
        self.assertEqual(failed.returncode, 2)
        self.assertEqual(failed.stdout, "")
        self.assertIn("scan line 3", failed.stderr)
        self.assertIn("scan line 6", failed.stderr)
        self.assertIn("1900z", failed.stderr)
        unknown = run("plan", "-", "--catalog", "examples/catalog.csv", stdin="barcode\nMISSING\n")
        self.assertIn("scan line 2: barcode 'MISSING' is missing", unknown.stderr)
        duplicate = run("plan", "-", stdin="barcode,call_number\n0002,B1.A4\n0002,B1.A5\n")
        self.assertIn("line 3: duplicate barcode '0002', first seen on line 2", duplicate.stderr)

    def test_malformed_csv_and_empty_shelf(self):
        for data in ["", "barcode\n", "barcode,call_number\nA,QA2.A4,extra\n",
                     'barcode,call_number\nA,"QA2.A4\n', "barcode,call_number\n,QA1.A3\n"]:
            with self.subTest(data=data):
                result = run("plan", "-", stdin=data)
                self.assertEqual((result.returncode, result.stdout), (2, ""))
        empty = run("plan", "-", "--json", stdin="\ufeffbarcode,call_number\n")
        self.assertEqual(json.loads(empty.stdout)["moves"], [])

    def test_file_pipe_utf8_and_crlf_parity(self):
        catalog = (HERE / "examples/catalog.csv").read_bytes().replace(b"\n", b"\r\n")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "catalog.csv"
            for suffix, expected in [(b"extra,\xc3\xa9\r\n", 0), (b"extra,unscanned\xff\r\n", 2)]:
                data = b"\xef\xbb\xbf" + catalog + suffix
                path.write_bytes(data)
                outputs = []
                for arg in [str(path), "-"]:
                    result = subprocess.run([sys.executable, "shelf.py", "plan", "examples/scanner.csv",
                                             "--json", "--catalog", arg], cwd=HERE, capture_output=True, input=data)
                    self.assertEqual(result.returncode, expected, (arg, result.stderr))
                    if expected:
                        self.assertEqual(result.stdout, b"")
                        self.assertIn(b"utf-8", result.stderr)
                    outputs.append(result.stdout)
                self.assertEqual(*outputs)

    def test_shuffled_large_shelf(self):
        sequence = list(range(5000))
        random.Random(20261201).shuffle(sequence)
        books = ranked(sequence)
        plan = make_plan(books)
        self.assertEqual(check_plan(books, plan), list_replay(books, plan))


class Rescan(unittest.TestCase):
    def setUp(self):
        self.original = "evidence/catalog-plan.json"
        self.plan = json.loads((HERE / self.original).read_text())

    def test_discrepancies_report_positions_and_scope(self):
        result = run("rescan", self.original, "examples/rescan-incomplete.csv", "--json")
        self.assertEqual(result.returncode, 1, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["status"], "inventory_mismatch")
        self.assertEqual(report["missing"], [{"barcode": "D-015", "call_number": "QA76.3155 .B45", "target_position": 3}])
        self.assertEqual(report["unexpected"], [{"barcode": "LOAN-441", "rescan_position": 4, "rescan_line": 5}])
        self.assertEqual((report["matched_count"], report["minimum_common_relocations"], report["moves"]), (8, 1, None))

    def test_exact_copy_order_and_zero_exit(self):
        target = self.plan["target"]
        def inspect(barcodes):
            return run("rescan", self.original, "-", "--json", stdin="barcode\n"+"\n".join(barcodes)+"\n")
        verified = inspect(target)
        self.assertEqual(verified.returncode, 0)
        self.assertEqual(json.loads(verified.stdout)["moves"], [])
        swapped = target.copy()
        i = swapped.index("D-073")
        swapped[i], swapped[i+1] = swapped[i+1], swapped[i]
        result = inspect(swapped)
        self.assertEqual(result.returncode, 1)
        report = json.loads(result.stdout)
        self.assertEqual((report["status"], report["minimum_common_relocations"]), ("order_mismatch", 1))
        move = report["moves"][0]
        swapped.remove(move["barcode"])
        swapped.insert(swapped.index(move["before"]), move["barcode"])
        self.assertEqual(swapped, target)

    def test_invalid_scan_manifest_and_double_stdin(self):
        dup = run("rescan", self.original, "-", stdin="barcode\nD-1\nD-1\n")
        self.assertEqual((dup.returncode, dup.stdout), (2, ""))
        self.assertIn("rescan line 3: duplicate", dup.stderr)
        both = run("rescan", "-", "-")
        self.assertEqual((both.returncode, both.stdout), (2, ""))
        for update in [dict(barcode=[]), dict(barcode="D-014"), dict(call_number=None),
                       dict(scan_line=True), dict(catalog_line=1), dict(extra=3)]:
            plan = copy.deepcopy(self.plan)
            plan["scan"][0].update(update)
            result = run("rescan", "-", "examples/rescan-pending.csv", stdin=json.dumps(plan))
            self.assertEqual((result.returncode, result.stdout), (2, ""), update)
        tampered = self.plan | {"moves": []}
        result = run("rescan", "-", "examples/rescan-incomplete.csv", stdin=json.dumps(tampered))
        self.assertEqual((result.returncode, result.stdout), (2, ""))

    def test_empty_membership_cases(self):
        empty = make_plan([])
        self.assertEqual(compare_rescan(empty, {})["status"], "verified")
        only_new = compare_rescan(empty, {"Z": (2, "Z")})
        self.assertEqual(only_new["status"], "inventory_mismatch")
        self.assertIsNone(only_new["moves"])
        only_missing = compare_rescan(self.plan, {})
        self.assertEqual(len(only_missing["missing"]), len(self.plan["target"]))

    def test_recovery_witness_from_observed_order(self):
        result = run("rescan", self.original, "examples/rescan-pending.csv", "--json")
        self.assertEqual(result.returncode, 1)
        report = json.loads(result.stdout)
        with (HERE / "examples/rescan-pending.csv").open() as f:
            physical = [r["barcode"] for r in csv.DictReader(f)]
        for instruction in report["moves"]:
            physical.remove(instruction["barcode"])
            successor = instruction["before"]
            physical.insert(len(physical) if successor is None else physical.index(successor), instruction["barcode"])
        self.assertEqual(physical, self.plan["target"])
        confirmed = run("rescan", self.original, "-", stdin="barcode\n"+"\n".join(physical))
        self.assertEqual(confirmed.returncode, 0, confirmed.stderr)
        self.assertIn("Verified", confirmed.stdout)


if __name__ == "__main__":
    unittest.main()
