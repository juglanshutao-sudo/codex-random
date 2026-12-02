import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import licensefork as lf
from test_licensefork import POLICY, RELEASE, RULES, run_cli


def package(i, expr):
    return {"name": f"pkg-{i}", "SPDXID": f"SPDXRef-{i}", "licenseConcluded": expr}


class AuditTests(unittest.TestCase):
    def test_identity_and_local_continuation(self):
        rows = [package("a.b-3", "MIT"), package("dup", "MIT"), None,
                {"SPDXID": 12, "name": []}, package("dup", "MIT"),
                package("other", "MIT"), package("s", "BSD-3-Clause"), package("bad/id", "MIT")]
        doc = {"spdxVersion": "SPDX-2.3", "packages": rows, "files": [{"SPDXID": "SPDXRef-other"}]}
        report = lf.batch(doc, "licenseConcluded", RULES)
        self.assertEqual([r["status"] for r in report], ["allow","error","error","error","error","error","allow","error"])
        self.assertEqual(report[1]["reason"], report[4]["reason"])
        self.assertEqual(report[3]["reason"], "missing or invalid name, missing or invalid SPDXID")
        self.assertTrue(all("witness" not in r for r in report if r["status"] == "error"))

    def test_scope_matrix(self):
        ns, label, text = "urn:sample:one", "LicenseRef-A", "Allowed.\n"
        h = hashlib.sha256(text.encode()).hexdigest()
        bind = {"atom": label, "documentNamespace": ns, "extractedTextSha256": h}
        rules = lf.make_policy({"allow": [bind, label, "MIT"]})
        info = {"licenseId": label, "extractedText": text}
        cases = [(ns, [info], "allow"), ("urn:sample:two", [info], "review"),
                 (ns, [{**info, "extractedText": text.strip()}], "review"),
                 (ns, [info, info], "review"), (ns, [], "review"),
                 (None, [info], "review"), (ns, [{**info, "extractedText": {}}], "review")]
        for namespace, definitions, status in cases:
            doc = {"spdxVersion": "SPDX-2.3", "documentNamespace": namespace,
                   "hasExtractedLicensingInfos": definitions,
                   "packages": [package(1, label), package(2, label + " OR MIT")]}
            row, other = lf.batch(doc, "licenseConcluded", rules)
            self.assertEqual(row["status"], status)
            self.assertEqual(other["status"], "allow")
            if status == "allow":
                self.assertEqual(row["proof"]["binding"]["extractedTextSha256"], h)
                self.assertEqual(row["witness"][0]["rule"], "/allow/0")
                self.assertEqual(lf.batch(doc, "licenseConcluded", lf.make_policy({"allow":[label]}))[0]["status"],"review")
        self.assertEqual(lf.assess(label, rules)["status"], "review")
        self.assertEqual(lf.assess("DocumentRef-x:" + label, rules)["status"], "review")

    def test_custom_with_needs_separate_bound_rule(self):
        ns, text, label = "urn:foo", "x", "LicenseRef-A"
        context = lf.document_context({"documentNamespace": ns, "hasExtractedLicensingInfos":
                                        [{"licenseId": label, "extractedText": text}]})
        rule = {"atom": label, "documentNamespace": ns, "extractedTextSha256": lf.digest(b"x")}
        composite = label + " WITH LLVM-exception"
        rules = lf.make_policy({"allow": [rule], "deny": [{**rule, "atom": composite}]})
        self.assertEqual(lf.assess(label, rules, context)["status"], "allow")
        self.assertEqual(lf.assess(composite, rules, context)["status"], "deny")

    def test_input_and_effective_policy_digests(self):
        report = json.loads(run_cli("sbom", RELEASE).stdout)["provenance"]
        source = report["document"]
        self.assertEqual(source["inputSha256"], "2ad0a9f240f8c94f3bb44d9053d3b04f1b6644d27a39bf37d8517d9ff47853bc")
        self.assertTrue(source["documentNamespace"].startswith("https://"))
        self.assertEqual(report["policy"]["inputSha256"], lf.digest(POLICY.read_bytes()))
        with tempfile.TemporaryDirectory() as temp:
            one, two = [Path(temp) / k for k in ("one", "two")]
            one.write_text('{"allow":["MIT","BSD-3-Clause"]}')
            two.write_text(' { "allow": ["bsd-3-clause", "mit"] }\n')
            a, b = lf.load_policy(one)[1], lf.load_policy(two)[1]
            self.assertNotEqual(a["inputSha256"], b["inputSha256"])
            self.assertEqual(a["effectiveSha256"], b["effectiveSha256"])
            two.write_text('{"review":["MIT"],"allow":["BSD-3-Clause"]}')
            self.assertNotEqual(a["effectiveSha256"], lf.load_policy(two)[1]["effectiveSha256"])
