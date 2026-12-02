import json
import tempfile
import unittest
from pathlib import Path

from test_licensefork import HERE, RELEASE, run_cli
from test_provenance import package

PROPOSED = HERE / "examples/proposed-policy.json"


class CompareTests(unittest.TestCase):
    def test_published_receipt(self):
        proc = run_cli("compare", RELEASE, "--candidate-policy", PROPOSED)
        self.assertEqual(proc.returncode, 1)
        receipt = HERE / "evidence/release-policy-comparison.json"
        self.assertEqual(proc.stdout, receipt.read_text())
        report = json.loads(proc.stdout)
        data = report["comparison"]
        self.assertEqual((data["packages"], data["changed"], data["unchanged"]), (25, 1, 24))
        change, = data["changes"]
        self.assertEqual(change["pointer"], "/packages/5/licenseConcluded")
        self.assertEqual((change["baseline"]["status"], change["candidate"]["status"]), ("allow", "review"))
        self.assertEqual(data["candidateCounts"], {"review": 25})
        self.assertEqual(change["atoms"][0]["candidate"]["rule"], "/review/2")

    def test_same_status_switches_branch_and_preserves_input_errors(self):
        s = "PSF-2.0 OR (MIT AND BSD-3-Clause)"
        doc = {"spdxVersion": "SPDX-2.3", "packages": [package("one", s),
               package("two", "MIT OR PSF-2.0"), package("three", "MIT AND"), {}, package("four", "MIT")]}
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "doc.json"
            path.write_text(json.dumps(doc))
            proc = run_cli("compare", path, "--candidate-policy", PROPOSED)
        self.assertEqual(proc.returncode, 2)
        diff = json.loads(proc.stdout)["comparison"]
        self.assertEqual((diff["changed"], diff["unchanged"], len(diff["errors"])), (2, 1, 2))
        a, b = diff["changes"]
        self.assertEqual((a["baseline"]["status"], a["candidate"]["status"]), ("allow", "allow"))
        self.assertEqual(a["choices"][0]["baseline"], {"selectable": [0, 1], "chosen": 0})
        self.assertEqual(a["choices"][0]["candidate"], {"selectable": [1], "chosen": 1})
        self.assertEqual([x["atom"] for x in a["candidate"]["witness"]], ["MIT", "BSD-3-Clause"])
        self.assertEqual(b["choices"][0]["candidate"], {"selectable": [0], "chosen": 0})
        self.assertEqual(diff["errors"][0]["span"], [7, 7])

    def test_raw_policy_edits_do_not_change_decisions(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "reordered.json"
            old = json.loads((HERE / "examples/policy.json").read_text())
            path.write_text(json.dumps({k: v[::-1] for k, v in old.items()}))
            report = json.loads(run_cli("compare", RELEASE, "--candidate-policy", path).stdout)
        self.assertEqual(report["comparison"]["changed"], 0)
        self.assertEqual(report["comparison"]["unchanged"], 25)
        old, new = (report["provenance"][k] for k in ("policy", "candidatePolicy"))
        self.assertEqual(old["effectiveSha256"], new["effectiveSha256"])
        self.assertNotEqual(old["inputSha256"], new["inputSha256"])

    def test_missing_candidate(self):
        proc = run_cli("compare", RELEASE)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("requires --candidate-policy", proc.stderr)
