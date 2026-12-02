"""Black-box bundle checks and independent complete-family enumeration oracle."""
from itertools import combinations, product
import json
from pathlib import Path
import tempfile
import unittest

from alternatives import enumerate_cores
from checker import check
from dimacs import parse, read_bytes
from test_court import EXAMPLES, cli


class Alternatives(unittest.TestCase):
    def test_all_two_variable_families(self):
        # Compute a global catalogue directly from the four truth-table rows.
        # Restrict it to each input, converting IDs to that file's local numbering.
        terms = [tuple(i * sign for i, sign in enumerate(pattern, 1) if sign)
                 for pattern in product((-1, 0, 1), repeat=2)]
        rows = list(product((False, True), repeat=2))
        satisfiable = {}
        for size in range(len(terms) + 1):
            for source in combinations(range(len(terms)), size):
                satisfiable[frozenset(source)] = any(
                    all(any(row[abs(lit)-1] == (lit > 0) for lit in terms[i]) for i in source)
                    for row in rows)
        catalogue = [subset for subset, sat in satisfiable.items()
                     if not sat and all(satisfiable[subset - {i}] for i in subset)]
        for source_ids in satisfiable:
            order = sorted(source_ids)
            text = f"p cnf 2 {len(order)}\n" + "".join(
                " ".join(map(str, (*terms[i], 0))) + "\n" for i in order)
            formula = parse(text.encode())
            report, files = enumerate_cores(formula, 32, 4096)
            expected = {frozenset(order.index(i) + 1 for i in subset)
                        for subset in catalogue if subset <= source_ids}
            actual = {frozenset(item["ids"]) for item in report["cores"]}
            self.assertTrue(report["complete"])
            self.assertEqual(actual, expected)
            self.assertEqual(len(actual), len(report["cores"]))
            self.assertEqual(report["status"], "UNSAT" if expected else "SAT")
            for cert in files.values():
                check(formula, cert)

    def test_limits_and_duplicate_occurrences(self):
        form = parse(b"p cnf 1 3\n1 0 1 0 -1 0")
        exact, _ = enumerate_cores(form, 2, 8)
        self.assertTrue(exact["complete"])
        self.assertEqual([i["ids"] for i in exact["cores"]], [[1, 3], [2, 3]])
        partial, _ = enumerate_cores(form, 1, 8)
        self.assertFalse(partial["complete"])
        self.assertEqual(partial["stop_reason"], "additional-core-found")
        self.assertEqual(len(partial["cores"]), 1)
        budget, _ = enumerate_cores(form, 2, 1)
        self.assertEqual(budget["status"], "UNSAT")
        self.assertFalse(budget["complete"])
        self.assertEqual(budget["stop_reason"], "subset-budget")
        self.assertEqual(budget["examined_subsets"], 1)
        self.assertEqual(budget["cores"], [])
        two_empty, files = enumerate_cores(parse(b"p cnf 0 2\n0 0"), 2, 4)
        self.assertTrue(two_empty["complete"])
        self.assertEqual([i["ids"] for i in two_empty["cores"]], [[1], [2]])
        self.assertEqual(files["core-001.json"]["witnesses"][0]["model"], [])

    def test_sat_fast_path_and_profile(self):
        f = parse(b"p cnf 14 1\n14 0")
        result, files = enumerate_cores(f, 1, 1)
        self.assertTrue(result["complete"])
        self.assertEqual(result["stop_reason"], "satisfying-model")
        self.assertEqual(result["examined_subsets"], 0)
        self.assertTrue(files["sat.json"]["model"][13])
        check(f, files["sat.json"])
        for settings in ((0, 1), (33, 1), (1, 0), (1, 65537)):
            with self.assertRaises(ValueError):
                enumerate_cores(f, *settings)
        upper = parse(b"p cnf 14 16\n14 0 -14 0\n" + b"1 -1 0\n" * 14)
        exhausted, certs = enumerate_cores(upper, 1, 65536)
        self.assertEqual(exhausted["examined_subsets"], 65536)
        self.assertTrue(exhausted["complete"])
        check(upper, certs["core-001.json"])
        with self.assertRaisesRegex(ValueError, "16 source clauses"):
            enumerate_cores(parse(b"p cnf 0 17\n" + b"0 " * 17), 4, 20)

    def test_published_bundles_and_public_verification(self):
        src = EXAMPLES / "rehearsal.cnf"
        expected = EXAMPLES / "rehearsal-bundle"
        with tempfile.TemporaryDirectory() as temp:
            dest = Path(temp) / "bundle"
            result = cli("alternatives", src, "-o", dest)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("3 core(s), complete", result.stdout)
            for example in expected.iterdir():
                self.assertEqual(read_bytes(dest / example.name), read_bytes(example))
            manifest = json.loads(read_bytes(dest / "manifest.json"))
            for record in manifest["cores"]:
                verified = cli("verify", src, dest / record["certificate"])
                self.assertEqual(verified.returncode, 0, verified.stderr)
            before = read_bytes(dest / "manifest.json")
            self.assertEqual(cli("alternatives", src, "-o", dest).returncode, 2)
            self.assertEqual(read_bytes(dest / "manifest.json"), before)
            limited = cli("alternatives", src, "-o", Path(temp) / "limited", "--max-results", 1)
            self.assertIn("partial (additional-core-found)", limited.stdout)


if __name__ == "__main__":
    unittest.main()
