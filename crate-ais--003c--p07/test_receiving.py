import json
import subprocess
import sys
import unittest

from crate_ai import GS, parse


def command(action, source, *options):
    return subprocess.run([sys.executable, "-B", "crate_ai.py", action, "--year", "2026", *options],
                          input=source.encode(), capture_output=True)


class DuplicateTests(unittest.TestCase):
    def test_conflict_blocks_all_output_formats(self):
        raw = "]d210RED" + GS + "10BLUE"
        for action in ["inspect", "encode", "bracket"]:
            with self.subTest(action):
                outcome = command(action, raw)
                self.assertEqual(outcome.returncode, 2)
                self.assertFalse(outcome.stdout)
                problem = json.loads(outcome.stderr)["error"]
                self.assertEqual(problem["code"], "conflicting_ai")
                self.assertEqual([(s["value"], s["span"]) for s in problem["occurrences"]],
                                 [("RED", [3,8]), ("BLUE", [9,15])])

    def test_agreeing_repeat_keeps_provenance(self):
        report = parse("(37)36(37)36", 2026)
        self.assertEqual(len(report["fields"]), 2)
        self.assertEqual(report["warnings"][0]["code"], "repeated_ai")
        self.assertEqual([s["span"] for s in report["warnings"][0]["occurrences"]], [[0,6],[6,12]])


class PalletTests(unittest.TestCase):
    sscc = "(00)006141411234567890"

    def check(self, records, *options):
        return command("pallet", json.dumps(records), *options)

    def reject(self, records, *options):
        outcome = self.check(records, *options)
        self.assertEqual(outcome.returncode, 2)
        self.assertEqual(outcome.stdout, b"")
        return json.loads(outcome.stderr)["error"]["issues"]

    def test_realistic_receipt_reordered_and_repeated(self):
        records = ["]d20206400001111196", self.sscc, "(37)36", "(37)36", "(15)280200(10)COLD-04"]
        for order in (records, list(reversed(records))):
            output = self.check(order, "--require", "02,10,15,37")
            self.assertEqual(output.returncode, 0, output.stderr)
            report = json.loads(output.stdout)
            self.assertEqual(report["sscc"], "006141411234567890")
            quantity = report["fields"]["37"]
            self.assertEqual(quantity["interpreted"], 36)
            self.assertEqual(len(quantity["origins"]), 2)
            for field in report["fields"].values():
                for origin in field["origins"]:
                    start, end = origin["value_span"]
                    self.assertEqual(order[origin["carrier"] - 1][start:end], field["value"])

    def test_contradictory_pallets_and_counts(self):
        records = [self.sscc, "(00)164000010000517889", "(02)06400001111196(37)36", "(37)63"]
        issues = self.reject(records)
        self.assertEqual([i["ai"] for i in issues], ["00", "37"])
        for issue in issues:
            self.assertEqual(issue["code"], "conflicting_ai")
            for occ in issue["occurrences"]:
                start, end = occ["value_span"]
                self.assertEqual(records[occ["carrier"]-1][start:end], occ["value"])

    def test_dependencies_and_table_scope(self):
        issue = self.reject([self.sscc, "(37)36"])[0]
        self.assertEqual(issue["requires_one_of"], ["02"])
        self.assertEqual(issue["occurrences"][0]["carrier"], 2)
        issue = self.reject([self.sscc, "(02)06400001111196"])[0]
        self.assertEqual(issue["requires_one_of"], ["37"])
        self.assertEqual(self.reject(["(02)06400001111196(37)36"])[0]["ai"], "00")
        self.assertEqual(self.reject([self.sscc], "--require", "10")[0]["ai"], "10")
        mixed = self.reject([self.sscc, "(01)09520123456788", "(02)06400001111196(37)36"])
        self.assertEqual([i["ais"] for i in mixed], [["01","02"], ["01","37"]])
        self.assertEqual(self.check([self.sscc]).returncode, 0)
        self.assertEqual(self.check([self.sscc, "(01)09520123456788(21)SN7"]).returncode, 0)

    def test_invalid_carrier_is_atomic(self):
        records = [self.sscc, "(00)006141411234567899", "(10)A(10)B"]
        issues = self.reject(records)
        self.assertEqual([(i["code"], i["carrier"]) for i in issues],
                         [("check_digit",2), ("conflicting_ai",3)])
        self.assertEqual(issues[1]["occurrences"][0]["span"], [0,5])
        for malformed in ([], None, {"sscc": self.sscc}, ["", False]):
            self.assertTrue(self.reject(malformed))
        self.assertEqual(json.loads(command("pallet", "[").stderr)["error"]["issues"][0]["code"], "manifest_json")

    def test_loss_and_quantity_spelling(self):
        cases = [self.sscc, "(02)06400001111196(37)36", "10X17280200"]
        self.assertEqual(self.reject(cases, "--require", "17")[0]["ai"], "17")
        self.assertEqual(self.reject(cases+["(37)036"])[0]["code"], "conflicting_ai")
