from pathlib import Path
import json
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parent


def cli(args, data=None):
    return subprocess.run([sys.executable, str(ROOT / "journal.py"), *args],
                          input=data, capture_output=True, text=True)


def audit(data, *args):
    result = cli(["-", "--format", "json", *args], data)
    if result.returncode != 0:
        raise AssertionError(result.stderr)
    return json.loads(result.stdout)


def block(name, rows):
    return f"!Account\nN{name}\n^\n!Type:Bank\n" + rows


def transaction(amount, label, date="2025-01-01"):
    return f"D{date}\nT{amount}\nL{label}\n^\n"


class JournalTests(unittest.TestCase):
    def test_payroll(self):
        r = audit((ROOT / "examples/payday.qif").read_text())
        self.assertEqual(r["summary"], {"transactions": 7, "imbalances": 1,
                         "matched_pairs": 1, "unmatched_legs": 1,
                         "ambiguous_legs": 3, "withheld_legs": 0})
        self.assertEqual(r["transactions"][1]["difference_cents"], -1)
        leg = r["transactions"][0]["allocations"][-1]
        self.assertEqual((leg["class"], leg["memo"], leg["category"], leg["target"]),
                         ("Studio", "Regular savings", "[Reserve]/Studio", "Reserve"))
        self.assertEqual(r["pairs"][0]["gap_days"], 1)

    def test_nonconserving_transfer_withheld(self):
        bad = block("A", "D2025-04-04\nT-6\nS[B]\n$-5\n^\n")
        reverse = block("B", transaction("5", "[A]", "2025-04-04"))
        r = audit(bad + reverse)
        self.assertEqual([leg["status"] for leg in r["transfers"]], ["withheld","unmatched"])
        self.assertEqual(r["pairs"], [])

    def test_no_double_counting_parent_category(self):
        r = audit(block("A", "D2025-01-01\nT1.00\nL[B]\nSFoo\n$1\n^\n"))
        self.assertEqual(r["transfers"], [])

    def test_bad_qif_line(self):
        for body, clue in [("D2025-01-01\nT1,23\n^\n","amount"),
                           ("D2025-01-01\nT0\n$4\n^\n","split"),
                           ("D2025-01-01\nT1\n","terminator"),
                           ("D2025-02-29\nT1\n^\n","date"),
                           ("D2025-01-01\nT1\nSFood\n^\n","amount")]:
            with self.subTest(clue=clue):
                p = cli(["-"], block("A", body))
                self.assertEqual(p.returncode, 2)
                self.assertRegex(p.stderr, r"line [0-9]+")
                self.assertIn(clue, p.stderr)
                self.assertEqual(p.stdout, "")

    def test_year_and_currency(self):
        data = block("A", transaction("-99,999.70", "[B]", " 2/ 1'05"))
        r = audit(data, "--date-order", "dmy")
        self.assertEqual(r["transactions"][0]["date"], "2005-01-02")
        self.assertEqual(r["transactions"][0]["amount_cents"], -9999970)

    def test_quicken_space_padded_year(self):
        data = block("Desk", transaction("4.75", "Income", "1/ 1' 0"))
        self.assertEqual(audit(data)["transactions"][0]["date"], "2000-01-01")

    def test_gap_and_positive_split(self):
        data = (block("A", transaction("-1", "[B]")) +
                block("B", transaction("1", "[A]", "2025-01-03")))
        self.assertEqual(len(audit(data, "--days", "1")["pairs"]), 0)
        self.assertEqual(len(audit(data, "--days", "2")["pairs"]), 1)

    def test_self_and_opening(self):
        data = block("A", "D2025-01-01\nT500\nPOpening Balance\nL[A]\n^\n"
                         + transaction("-1", "[A]"))
        r = audit(data)
        self.assertEqual(len(r["transfers"]), 1)
        self.assertEqual(r["transfers"][0]["status"], "withheld")

    def test_check_status(self):
        for name, code in [("payday", 1), ("clean", 0)]:
            p = cli([str(ROOT / f"examples/{name}.qif"), "--check"])
            self.assertEqual(p.returncode, code)
            self.assertIn("Split Journal",p.stdout)

    def test_provenance_for_uncategorized_and_split(self):
        data = ("!Type:Bank\nD2026-04-05\nPClipper\nMNo category appears in source\nT-47.25\n^\n"
                "D2026-04-06\nT2\nU2.00\nSIncome\nECash\n$2\n^\n")
        first, second = audit(data, "--account", "Desk")["transactions"]
        part = first["allocations"][0]
        self.assertEqual(part["line"], 5)
        self.assertIsNone(part["category_line"])
        self.assertEqual(part["amount_lines"], [5])
        self.assertEqual(part["memo_line"], 4)
        self.assertEqual(second["amount_lines"], [8,9])
        split = second["allocations"][0]
        self.assertEqual([split["category_line"],split["memo_line"],split["amount_lines"]],
                         [10,11,[12]])

    def test_unsupported_section(self):
        p = cli(["-"], "!Type:Invst\nD11/1/2020\n^\n")
        self.assertEqual(p.returncode, 2)
        self.assertIn("Invst",p.stderr)


if __name__ == "__main__":
    unittest.main()
