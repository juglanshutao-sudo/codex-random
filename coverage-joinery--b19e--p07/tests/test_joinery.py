import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import joinery


def info(body, source="a.c"):
    return f"SF:{source}\n{body}\nend_of_record\n"


class Semantics(unittest.TestCase):
    def collect(self, *items):
        issues = []
        result = joinery.aggregate("a.c", [(str(i), joinery.parse(v)[0]) for i, v in enumerate(items)], issues)
        return result, {i["code"] for i in issues}

    def test_unknown_zero_missing(self):
        one = info("BRDA:2,0,0,-\nBRDA:2,0,1,-\nBRDA:3,0,0,-")
        two = info("BRDA:2,0,0,0\nBRDA:2,0,1,4")
        s, issues = self.collect(one, two)
        self.assertFalse(issues)
        self.assertEqual([p["count"] for p in s["branches"]], [0, 4, None])
        self.assertEqual([len(p["observations"]) for p in s["branches"]], [2, 2, 1])
        self.assertEqual(s["summary"]["BRH"], 1)

    def test_incompatible_identity(self):
        one = info("VER:A\nDA:2,7,X\nBRDA:2,0,if(x,y),2\nFN:1,7,f\nFNDA:0,f")
        two = info("VER:B\nDA:2,1,Y\nBRDA:2,0,if(x,z),2\nFN:2,7,f\nFNDA:1,f")
        _, issues = self.collect(one, two)
        self.assertEqual(issues, {"version-conflict", "checksum-conflict",
                                  "branch-layout-conflict", "function-identity-conflict"})

    def test_partial_identity(self):
        s, issues = self.collect(info("VER:abc\nDA:1,3,chk"), info("DA:1,1"))
        self.assertFalse(issues)
        self.assertIsNone(s["version"])
        self.assertIsNone(s["lines"][0]["checksum"])
        self.assertEqual([v["code"] for v in s["warnings"]], ["missing-version", "missing-line-checksums"])

    def test_modern_aliases_and_reindexed_groups(self):
        a = info("FNL:4,7,10\nFNA:4,0,f<int,int>\nFNA:4,3,f2")
        b = info("FNA:0,1,f2\nFNA:0,0,f<int,int>\nFNL:0,7,10")
        s, issues = self.collect(a, b)
        self.assertFalse(issues)
        self.assertEqual(s["summary"]["FNF"], 1)
        self.assertEqual(s["summary"]["FNH"], 1)
        out = list(joinery.trace([s]))
        self.assertIn("FNA:0,4,f2", out)
        self.assertIn("FNA:0,0,f<int,int>", out)
        self.assertIn("FNL:0,7,10", out)
        s2, issues = self.collect("\n".join(out))
        self.assertFalse(issues)
        self.assertEqual(list(joinery.trace([s2])), out)

    def test_extent_conflict(self):
        _, issues = self.collect(info("FN:2,8,f\nFNDA:1,f"), info("FN:2,9,f\nFNDA:1,f"))
        self.assertEqual(issues, {"function-extent-conflict"})

    def test_reject_malformed(self):
        for data in ["", "SF:x", "DA:2,0", "end_of_record", info("DA:2,-3"), info("DA:0,5"),
                     info("FNDA:1,missing"), info("DA:1,1\nDA:1,1"), info("DA:1,1\nLH:0"),
                     info("FNL:3,2,1"), info("FNA:0,2,f"), info("MCDC:xyz"), info("TN:wrong"),
                     info("BRDA:7,0,,3"), "SF:first\nSF:second\nend_of_record"]:
            with self.subTest(data=data), self.assertRaises(joinery.TraceError):
                joinery.parse(data)


class Command(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name)

    def cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "joinery.py"), *args], cwd=self.home,
                              text=True, capture_output=True)

    def test_real_shards_and_reopen(self):
        inputs = [str(ROOT / "examples" / f"{name}.info") for name in ("negative", "range")]
        for dest, args in [("out", inputs), ("reopen", ["out/merged.info"]), ("reverse", inputs[::-1])]:
            r = self.cli("merge", *args, "--out", dest)
            self.assertEqual(r.returncode, 0, r.stderr)
        blobs = [(self.home / dest / "merged.info").read_bytes() for dest in ("out","reopen","reverse")]
        self.assertEqual(len(set(blobs)), 1)
        result = self.cli("explain", "out", "examples/grade.c", "8")
        self.assertEqual(result.returncode, 0)
        self.assertIn("TN=negative", result.stdout)
        self.assertIn("TN=range", result.stdout)
        result = self.cli("merge", *inputs, "--out", "out")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(blobs[0], (self.home / "out/merged.info").read_bytes())

    def test_singleton_alias_with_numeric_prefix_roundtrip(self):
        for i, span in enumerate(("5", "5,18")):
            label = f"modern{i}"
            (self.home / label).write_text(info(f"FNL:7,{span}\nFNA:7,2,12,worker"))
            merged = label + "-merged"
            again = label + "-reopened"
            for src, dest in [(label, merged), (merged + "/merged.info", again)]:
                r = self.cli("merge", src, "--out", dest)
                self.assertEqual(r.returncode, 0, r.stderr)
            a = json.loads((self.home / again / "audit.json").read_text())["sources"][0]["functions"][0]
            self.assertEqual((a["start"], a["end"]), (5, 18 if i else None))
            self.assertEqual([(p["name"], p["count"]) for p in a["aliases"]], [("12,worker", 2)])
            self.assertEqual((self.home / again / "merged.info").read_bytes(),
                             (self.home / merged / "merged.info").read_bytes())

    def test_audit_errors_are_atomic(self):
        (self.home / "one").write_text(info("DA:8,1\nBRDA:8,0,0,1\nFN:8,f\nFNDA:1,f"))
        self.assertEqual(self.cli("merge", "one", "--out", "ok").returncode, 0)
        path = self.home / "ok/audit.json"
        original = path.read_text()
        for case in ("empty", "bad-root", "record", "input", "at", "count", "negative-id", "definition"):
            with self.subTest(case=case):
                audit = json.loads(original)
                obs = audit["sources"][0]["branches"][0]["observations"][0]
                if case == "empty":
                    audit = {}
                elif case == "bad-root":
                    audit = []
                elif case == "record":
                    obs["record"] = "missing"
                elif case == "input":
                    audit["records"]["1.1"]["input"] = 9
                elif case == "negative-id":
                    audit["records"]["1.1"]["input"] = 0
                elif case == "definition":
                    audit["sources"][0]["functions"][0]["definitions"][0]["record"] = "lost"
                elif case == "at":
                    obs["at"] = "seven"
                else:
                    obs["count"] = 2
                path.write_text(json.dumps(audit))
                r = self.cli("explain", "ok", "a.c", "8")
                self.assertEqual(r.returncode, 2, r.stderr)
                self.assertEqual(r.stdout, "")
                self.assertIn("audit", r.stderr)
                self.assertNotIn("Traceback", r.stderr)

    def test_collision_is_transactional(self):
        (self.home / "a.info").write_text(info("DA:9,2,X", "/a/src/file.c"))
        (self.home / "b.info").write_text(info("DA:9,1,Y", "/b/src/file.c"))
        r = self.cli("merge","a.info","b.info","--map","/a=.","--map","/b=.","--out","out")
        self.assertEqual(r.returncode, 1)
        self.assertFalse((self.home / "out/merged.info").exists())
        report = json.loads((self.home / "out/audit.json").read_text())
        self.assertEqual(report["issues"][0]["code"], "checksum-conflict")
        self.assertEqual(report["sources"][0]["source"], "./src/file.c")

    def test_impact_groups_aliases_and_records_by_input(self):
        paired = "FNL:0,5\nFNA:0,0,alias\nFNA:0,1,fn"
        (self.home / "x").write_text(info("DA:5,1\nBRDA:5,0,0,-\n" + paired) +
                                     info("DA:5,2\nBRDA:5,0,0,0\n" + paired))
        (self.home / "y").write_text(info("DA:5,0\nBRDA:5,0,0,1\nFNL:9,5\nFNA:9,1,alias\nFNA:9,0,fn"))
        self.assertEqual(self.cli("merge", "x", "y", "--out", "ok").returncode, 0)
        result = self.cli("impact", "ok", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["covered"], {"lines": 1, "branches": 1, "functions": 1})
        x, y = report["shards"]
        self.assertEqual(x["hit"], {"lines": 1, "branches": 0, "functions": 1})
        self.assertEqual(y["hit"], {"lines": 0, "branches": 1, "functions": 1})
        self.assertEqual(x["unique"]["lines"], [{"source": "a.c", "line": 5}])
        self.assertEqual(y["unique"]["branches"], [{"source": "a.c", "line": 5, "block": "0", "branch": "0"}])
        self.assertFalse(any(s["unique"]["functions"] for s in [x, y]))

    def test_samefile_twice(self):
        (self.home / "a").write_text(info("DA:1,2"))
        os.link(self.home / "a", self.home / "b")
        r = self.cli("merge", "a", "b", "--out", "out")
        self.assertEqual(r.returncode, 1)
        self.assertIn("duplicate-input", r.stderr)

    def test_no_accidental_basename_merge(self):
        (self.home / "a").write_text(info("DA:1,1", "/src/a/foo.c") + info("DA:1,1", "/src/aa/foo.c"))
        r = self.cli("merge", "a", "--map", "/src/a=chosen", "--out", "out")
        self.assertEqual(r.returncode, 0)
        report = json.loads((self.home / "out/audit.json").read_text())
        self.assertEqual([s["source"] for s in report["sources"]], ["/src/aa/foo.c", "chosen/foo.c"])


if __name__ == "__main__":
    unittest.main()
