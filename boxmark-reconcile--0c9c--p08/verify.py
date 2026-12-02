"""Run in this directory with Python 3.9+; uses only the standard library."""
from itertools import product
from pathlib import Path
import json
import random
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
import boxmark

HERE = Path(__file__).resolve().parent
# Independent explicit alphabet table, multiplication and division check.
REFERENCE = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", [
    10,12,13,14,15,16,17,18,19,20,21,23,24,25,26,27,28,29,30,31,32,34,35,36,37,38]))
REFERENCE.update({str(i): i for i in range(10)})


def expected(body):
    value = sum(REFERENCE[c] * 2**i for i,c in enumerate(body))
    rem = value - (value // 11) * 11
    return str(0 if rem == 10 else rem)


class ReviewTests(unittest.TestCase):
    def test_saved_examples(self):
        for case in json.loads((HERE / "examples/cases.json").read_text()):
            with self.subTest(case=case["name"]):
                r = boxmark.reconcile(case["a"], case.get("b"), allow_a=case.get("allow_a", ()))
                self.assertEqual((r["status"], r["count"]), (case["status"], case["count"]))
                self.assertEqual(r["reads"]["A"]["raw"], case["a"])
                if "code" in case:
                    self.assertEqual(r["witnesses"][0]["code"], case["code"])

    def test_published_negative_is_only_a_diagnostic(self):
        r = boxmark.reconcile("MSCU4561810")
        self.assertEqual((r["reads"]["A"]["body_check"]["expected_digit"], r["witnesses"]), ("3", []))

    def test_ocr_witness_records_evidence(self):
        r = boxmark.reconcile("MSCU972I961", "MSCU9721961", allow_a=(8,))
        self.assertEqual(r["witnesses"][0]["choices"], {
            "A":[dict(position=8,observed="I",used="1",basis="permitted_ocr")], "B":[]})
        self.assertEqual(boxmark.reconcile("MSCU972I961",allow_a=(9,))["status"], "rejected")

    def test_public_api_permissions_and_limit(self):
        r = boxmark.reconcile("MSCU972I961", allow_a=iter([8, 8]))
        self.assertEqual((r["status"], r["reads"]["A"]["ocr_positions"]), ("unique_review", [8]))
        for kw in (dict(limit=0),dict(limit=101),dict(limit=True),dict(limit="1"),
                   dict(allow_a=[0]),dict(allow_a=[1.5]),dict(allow_a=None),
                   dict(allow_b=iter([8]))):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                boxmark.reconcile("MSCU9721961", **kw)

    def test_owner_letter_category_serial_and_fold(self):
        for owner in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
            for category in "UJZ":
                body = owner*3 + category + "000004"
                self.assertEqual(boxmark.reconcile(body+expected(body))["status"],"literal_match")
        self.assertEqual(boxmark.reconcile("MSCR9721961")["status"], "rejected")
        self.assertEqual(boxmark.checksum("MSCU878117")["remainder"], 10)

    def test_limited_witnesses_keep_complete_support(self):
        r = boxmark.reconcile("MSCU9721[09][56]1", limit=1)
        self.assertEqual((r["count"],len(r["witnesses"]),r["omitted"]), (2,1,1))
        self.assertEqual(r["differing_positions"], {"9":"09","10":"56"})

    def test_intersection_beyond_preview(self):
        r = boxmark.reconcile("MSCU9721[09][56]1","MSCU9721961",limit=1)
        self.assertEqual(r["witnesses"][0]["code"], "MSCU9721961")

    def test_huge_domain_exact_count(self):
        owner = "[ABCDEFGHIJKLMNOPQRSTUVWXYZ]"
        digit = "[0123456789]"
        r = boxmark.reconcile(owner*3 + "[UJZ]" + digit*7, limit=1)
        self.assertEqual(r["count"], 26**3 * 3 * 10**6)
        self.assertEqual(r["omitted"], r["count"]-1)
        self.assertEqual(len(r["differing_positions"]),11)

    def test_conflict_can_be_positional_or_joint(self):
        r = boxmark.reconcile("MSCU9721961","MSCU9721051")
        conflict = r["conflict"]
        self.assertEqual((conflict["kind"], conflict["common_combinations"]), ("disjoint_positions", 0))
        self.assertEqual([p["position"] for p in conflict["positions"]], [9, 10])
        r = boxmark.reconcile("MSCU9721[09]51", "MSCU97219[56]1")
        conflict = r["conflict"]
        self.assertEqual(r["incompatible_positions"], [])
        self.assertEqual((conflict["kind"], conflict["common_combinations"]), ("checksum_after_intersection",1))
        self.assertEqual(conflict["individual_witnesses"], {"A":"MSCU9721051","B":"MSCU9721961"})
        self.assertEqual(conflict["rejected_example"]["observation"], "MSCU9721951")
        self.assertEqual(conflict["rejected_example"]["expected_digit"], expected("MSCU972195"))

    def test_exhaustive_pairs_with_independent_reference(self):
        reads = []
        for left, right in product(("0","9","09"), ("5","6","56")):
            token = lambda d: d if len(d) == 1 else "[" + d + "]"
            raw = "MSCU9721" + token(left) + token(right) + "1"
            codes = {"MSCU9721" + x + y + "1" for x,y in product(left,right)
                     if expected("MSCU9721"+x+y) == "1"}
            reads.append((raw,codes))
        for (a, ca), (b, cb) in product(reads,repeat=2):
            report = boxmark.reconcile(a,b)
            self.assertEqual(set(ca & cb), {w["code"] for w in report["witnesses"]})
            if ca and cb and not ca & cb:
                conflict = report["conflict"]
                self.assertIn(conflict["individual_witnesses"]["A"],ca)
                self.assertIn(conflict["individual_witnesses"]["B"],cb)

    def test_seeded_bruteforce_and_support(self):
        rng = random.Random(9310)
        for _ in range(96):
            ds = [sorted(rng.sample(d, rng.choice((1,1,2)))) for d in boxmark.LAYOUT]
            items = sorted("".join(w) for w in product(*ds) if expected(w[:10]) == w[10])
            n, found, support = boxmark.solve(ds, 3)
            self.assertEqual((n,found), (len(items),items[:3]))
            self.assertEqual(support,["".join(sorted({code[i] for code in items})) for i in range(11)])

    def test_cli_saved_json_exit_status_and_error(self):
        with TemporaryDirectory() as d:
            output = Path(d) / "witness.json"
            for arg, exitcode in [("CSQU3054383",0),("CSQU3054384",1),("short",2)]:
                with output.open("w") as target:
                    call = subprocess.run([sys.executable,str(HERE/"boxmark.py"),arg,"--json"],stdout=target)
                self.assertEqual(call.returncode,exitcode)
                self.assertEqual(json.loads(output.read_text())["reads"]["A"]["raw"],arg)
            call = subprocess.run([sys.executable,str(HERE/"boxmark.py"),"CSQU3054383","--ocr-b","7"],capture_output=True)
            self.assertEqual(call.returncode,2)
            self.assertIn(b"requires a second",call.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
