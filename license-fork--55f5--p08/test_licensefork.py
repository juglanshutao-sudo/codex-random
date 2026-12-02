import gzip
import hashlib
import itertools
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import licensefork as lf

HERE = Path(__file__).resolve().parent
POLICY = HERE / "examples/policy.json"
RELEASE = HERE / "examples/Python-3.13.2.tgz.spdx.json.gz"
RULES = lf.make_policy(lf.read_json(POLICY))


def run_cli(*args):
    return subprocess.run([sys.executable, str(HERE / "licensefork.py"), *map(str, args),
                           "--policy", str(POLICY), "--json"], capture_output=True, text=True)


class PolicyTest(unittest.TestCase):
    def test_truth_tables(self):
        samples = ["GPL-2.0-only", "Apache-2.0", "MIT"]
        statuses = ["deny", "review", "allow"]
        for a, b, c in itertools.product(range(3), repeat=3):
            for form, oracle in [("{} OR {} AND {}", max(a, min(b, c))),
                                 ("({} OR {}) AND {}", min(max(a, b), c))]:
                source = form.format(samples[a], samples[b], samples[c])
                self.assertEqual(lf.assess(source, RULES)["status"], statuses[oracle], source)

    def test_exact_with(self):
        rules = lf.make_policy({"deny": ["Apache-2.0"], "allow": ["Apache-2.0 WITH LLVM-exception"]})
        self.assertEqual(lf.assess("APACHE-2.0 WITH llvm-exception", rules)["status"], "allow")
        self.assertEqual(lf.assess("Apache-2.0 WITH Bison-exception-2.2", rules)["status"], "review")
        self.assertEqual(lf.assess("Apache-2.0", rules)["status"], "deny")

    def test_proof(self):
        s = "(MIT OR BSD-3-Clause) AND (GPL-3.0-only OR Apache-2.0 WITH LLVM-exception)"
        r = lf.assess(s, RULES)
        left, right = [n["children"][0] for n in r["proof"]["children"]]
        self.assertEqual((left["selectable"], left["choice"]), ([0, 1], 0))
        self.assertEqual((right["selectable"], right["choice"]), ([1], 1))
        self.assertEqual(right["children"][0]["rule"], "/deny/1")
        for atom in r["witness"]:
            start, end = atom["span"]
            self.assertEqual(s[start:end], atom["atom"])
        self.assertEqual([a["rule"] for a in r["witness"]], ["/allow/0", "/allow/3"])

    def test_unresolved(self):
        for s, msg in [("M1T", "unrecognized"), ("MIT WITH MadeUp", "unrecognized"),
                       ("BSD-2-Clause", "no exact"), ("NOASSERTION", "SPDX package"), ("NONE", "SPDX package")]:
            r = lf.assess(s, RULES)
            self.assertEqual(r["status"], "review")
            self.assertIn(msg, r["proof"]["reason"])
        self.assertEqual(lf.assess("M1T AND GPL-2.0-only", RULES)["status"], "deny")

    def test_custom_ref_and_plus(self):
        ref = "DocumentRef-other:LicenseRef-123.A"
        rules = lf.make_policy({"allow": [ref, "CDDL-1.0+"]})
        self.assertEqual(lf.assess(ref, rules)["status"], "review")
        self.assertEqual(lf.assess(ref.lower(), rules)["status"], "error")
        self.assertEqual(lf.assess("CDDL-1.0", rules)["status"], "review")

    def test_errors_have_precise_offsets(self):
        for s, span in [("MIT AND", [7, 7]), ("(MIT) WITH X", [6, 10]),
                        ("MIT OR )", [7, 8]), ("MIT +", [4, 5]),
                        ("NOASSERTION OR MIT", [0, 11]), ("LicenseRef-A+", [0, 13]),
                        ("MIT or BSD", [4, 6]), ("MIT WITH", [8, 8]), ("", [0, 0])]:
            r = lf.assess(s, RULES)
            self.assertEqual((r["status"], r["span"]), ("error", span), s)

    def test_invalid_rules(self):
        for p in [{"allow": ["M1T"]}, {"allow": ["MIT OR BSD-3-Clause"]},
                  {"allow": ["MIT"], "deny": ["mit"]}, {"require": []}, {"allow": "MIT"}]:
            with self.assertRaises(ValueError):
                lf.make_policy(p)

    def test_limits_and_wide_input(self):
        self.assertEqual(lf.assess("(" * 50 + "MIT" + ")" * 50, RULES)["status"], "error")
        r = lf.assess(" AND ".join(["(MIT OR BSD-3-Clause)"] * 100), RULES)
        self.assertEqual(len(r["witness"]), 100)


class CommandTest(unittest.TestCase):
    def test_real_release(self):
        digest = hashlib.sha256(gzip.decompress(RELEASE.read_bytes())).hexdigest()
        self.assertEqual(digest, "2ad0a9f240f8c94f3bb44d9053d3b04f1b6644d27a39bf37d8517d9ff47853bc")
        p = run_cli("sbom", RELEASE)
        self.assertEqual(p.returncode, 1)
        d = json.loads(p.stdout)
        self.assertEqual(d["counts"], {"allow": 1, "review": 24})
        py = next(r for r in d["rows"] if r["package"] == "CPython")
        self.assertEqual(py["witness"][0]["atom"], "PSF-2.0")
        p = run_cli("sbom", RELEASE, "--field", "licenseDeclared")
        self.assertEqual(json.loads(p.stdout)["counts"], {"review": 25})

    def test_continue_after_bad_package(self):
        doc = {"spdxVersion": "SPDX-2.3", "packages": [{"licenseDeclared": 2},
               {"licenseDeclared": "BSD-3-Clause OR"}, {}, {"licenseDeclared": "MIT"}]}
        for i, row in enumerate(doc["packages"]):
            row.update(name=f"pkg-{i}", SPDXID=f"SPDXRef-{i}")
        with tempfile.TemporaryDirectory() as temp:
            f = Path(temp) / "doc.json"
            f.write_text(json.dumps(doc))
            p = run_cli("sbom", f, "--field", "licenseDeclared")
        self.assertEqual(p.returncode, 2)
        d = json.loads(p.stdout)
        self.assertEqual(d["counts"], {"allow": 1, "review": 1, "error": 2})
        self.assertEqual(d["rows"][1]["pointer"], "/packages/1/licenseDeclared")

    def test_cli(self):
        for s, code in [("MIT", 0), ("GPL-3.0-only", 1), ("MIT WITH", 2)]:
            p = run_cli("expr", s)
            self.assertEqual(p.returncode, code)
            self.assertEqual(json.loads(p.stdout)["rows"][0]["expression"], s)


if __name__ == "__main__":
    unittest.main()
