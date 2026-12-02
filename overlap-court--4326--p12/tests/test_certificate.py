import copy
import itertools
import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from certificate import critical_sites, make_proof, verify
from rewrite import Rule, check, peaks, read_rules

ROOT = Path(__file__).resolve().parents[1]


def fixture(name):
    return read_rules(json.loads((ROOT / "fixtures" / f"{name}.json").read_text()))


class Certificates(unittest.TestCase):
    def test_independent_coverage_and_all_binary_certificates(self):
        options = [(x+y, z) for x in "ab" for y in "ab" for z in ("", "a", "b")]
        for pair in itertools.combinations(options, 2):
            rules = [Rule(str(i), a, b) for i, (a, b) in enumerate(pair)]
            searched = {(w, tuple(sorted((s["rule"], s["at"]) for s in (a,b))))
                        for w, _, a, b in peaks(rules)}
            self.assertEqual(critical_sites(rules), searched)
            report = check(rules, 10)
            proof = make_proof(rules, report)
            with patch("rewrite.Search", side_effect=AssertionError("回放意外调用搜索器")):
                self.assertEqual(verify(rules[::-1], proof)["claim"], report["status"])

    def test_endpoint_tampering_and_missing_coverage(self):
        r = fixture("diamond")
        original = make_proof(r, check(r, 100))
        for replacement in (True, -1, 2):
            proof = copy.deepcopy(original)
            proof["diagrams"][0]["paths"][0][0]["at"] = replacement
            with self.assertRaises(ValueError):
                verify(r, proof)
        for field, value in [("rule", "missing"), ("to", "fabricated")]:
            proof = copy.deepcopy(original)
            proof["diagrams"][0]["paths"][0][-1][field] = value
            with self.assertRaises(ValueError):
                verify(r, proof)
        for rows in [[], original["diagrams"] * 2]:
            with self.assertRaises(ValueError):
                verify(r, {**original, "diagrams": rows})
        with self.assertRaises(ValueError):
            verify(fixture("interior"), original)

    def test_reject_reducible_ends_and_same_ends(self):
        r = fixture("diamond")
        proof = make_proof(r, check(r, 100))
        proof["claim"] = "nonconfluent"
        with self.assertRaises(ValueError):
            verify(r, proof)
        proof["diagrams"][0]["paths"] = [p[:1] for p in proof["diagrams"][0]["paths"]]
        with self.assertRaises(ValueError):
            verify(r, proof)

    def test_multipeak_zero_peak_and_unresolved(self):
        r = fixture("free-cancel")
        proof = make_proof(r, check(r, 1))
        self.assertEqual(verify(r, proof)["diagrams"], 2)
        proof["diagrams"].pop()
        with self.assertRaises(ValueError):
            verify(r, proof)
        self.assertEqual(verify([], make_proof([], check([], 1)))["diagrams"], 0)
        self.assertIsNone(make_proof(fixture("diamond"), check(fixture("diamond"), 1)))

    def test_cli_proofs_roundtrip(self):
        def run(*args, stdin=None):
            return subprocess.run([sys.executable, "-B", "court.py", *args], cwd=ROOT,
                                  input=stdin, text=True, capture_output=True)
        for name, code in [("diamond", 0), ("coco-self", 1)]:
            rs = f"fixtures/{name}.json"
            export = run("check", rs, "--proof")
            self.assertEqual(export.returncode, code)
            receipt = run("verify", rs, "-", stdin=export.stdout)
            self.assertEqual(receipt.returncode, 0)
            self.assertTrue(json.loads(receipt.stdout)["verified"])
        capped = run("check", "fixtures/diamond.json", "--limit", "1", "--proof")
        self.assertEqual((capped.returncode, capped.stdout), (3, ""))
        self.assertEqual(run("verify", "-", "-", stdin="{}").returncode, 2)
        self.assertEqual(run("verify", "fixtures/diamond.json", "-", stdin="{}").returncode, 2)


if __name__ == "__main__":
    unittest.main()
