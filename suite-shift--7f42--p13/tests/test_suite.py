import gzip
import json
import lzma
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from debmodel import Universe, compare, parse, read
from suite_shift import analyze, changed

FIX = ROOT / "examples"
SCRIPT = ROOT / "suite_shift.py"


def stanza(name, version="1", fields=""):
    return f"Package: {name}\nVersion: {version}\nArchitecture: all\n{fields}\n\n"


def cli(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True)


class Model(unittest.TestCase):
    def test_version_order(self):
        ordered = ["0.99", "1~~", "1~rc1", "1", "1-0+deb1", "1-1~bpo1", "1-1", "1-1+b1",
                   "1.A", "1.+", "1.0008", "1.10", "1:0", "2:0"]
        # Dpkg sorts nondigits before digit runs according to the verrevcmp algorithm.
        import shutil
        if not shutil.which("dpkg"):
            self.skipTest("dpkg is an optional version-order oracle")
        for a in ordered:
            for b in ordered:
                expected = subprocess.run(["dpkg", "--compare-versions", a, "lt", b]).returncode == 0
                self.assertEqual(compare(a, b) < 0, expected, (a, b))
        self.assertEqual(compare("0:1.002-0", "1.2"), 0)

    def test_name_and_virtual_provisions(self):
        text = stanza("target", fields="Depends: mailer (>= 2)") + stanza("worker", fields="Provides: mailer")
        self.assertFalse(Universe(parse(text)).solve("target")["ok"])
        text += stanza("server", fields="Provides: mailer (= 2)\nConflicts: mailer")
        u = Universe(parse(text))
        self.assertEqual(set(u.solve("target")["plan"]), {"target", "server"})
        self.assertFalse(u.check("target", {"target", "server", "worker"}))

    def test_backtrack_pre_dependency_and_breaks(self):
        text = (stanza("target", fields="Pre-Depends: aa |\n bb, cc") +
                stanza("aa", fields="Breaks: cc (>= 1)") + stanza("bb") + stanza("cc"))
        self.assertEqual(set(Universe(parse(text)).solve("target")["plan"]), {"bb", "cc", "target"})

    def test_essential_cycle_and_missing(self):
        u = Universe(parse(stanza("aa", fields="Depends: bb") + stanza("bb", fields="Depends: aa")
                           + stanza("cc", fields="Essential: yes\nConflicts: bb")))
        self.assertTrue(u.solve("aa")["ok"])
        self.assertFalse(u.solve("aa", True)["ok"])
        self.assertFalse(u.solve("dd")["ok"])

    def test_fail_closed_inputs(self):
        for text in (stanza("aa", fields="Depends: bb:any"), stanza("aa", fields="Depends: bb [i386]"),
                     stanza("aa", fields="Provides: bb (>= 2)"), stanza("aa", fields="Breaks: bb | cc"),
                     stanza("aa", fields="Package: aa"), stanza("aa") * 2, stanza("aa", version="1-"),
                     stanza("aa").replace("all", "arm64")):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse(text)


class CLI(unittest.TestCase):
    def test_compare_replay_restore(self):
        a, b = (FIX / "real" / f"{s}.Packages" for s in ("bookworm", "trixie"))
        run = cli("compare", a, b, "liblzma-dev", "--batch", "liblzma5", "liblzma-dev")
        self.assertEqual(run.returncode, 0, run.stderr)
        obj = json.loads(run.stdout)
        self.assertEqual(obj["status"], "installable")
        self.assertEqual({tuple(c["apply"]) for c in obj["minimal_failures"]},
                         {("liblzma5",), ("liblzma-dev",)})
        self.assertEqual(obj["queries"], 4)
        with tempfile.TemporaryDirectory() as tmp:
            export = Path(tmp) / "replay.Packages"
            output = Path(tmp) / "report.json"
            run = cli("replay", a, b, "liblzma-dev", "--apply", "liblzma5", "--export", export,
                      "-o", output)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertFalse(json.loads(output.read_text())["result"]["ok"])
            self.assertFalse(Universe(read(export, "amd64")).solve("liblzma-dev")["ok"])

    def test_compression_input_safety(self):
        original = (FIX / "real/bookworm.Packages").read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp) / "Packages.gz", Path(tmp) / "Packages.xz"
            a.write_bytes(gzip.compress(original))
            b.write_bytes(lzma.compress(original))
            result = cli("compare", a, b, "libgcc-s1")
            self.assertEqual(json.loads(result.stdout)["queries"], 1)
            link = Path(tmp) / "hardlink"
            os.link(a, link)
            self.assertEqual(cli("compare", a, b, "libgcc-s1", "-o", link).returncode, 2)
            self.assertEqual(gzip.decompress(a.read_bytes()), original)

    def test_bad_batch_and_initially_broken(self):
        a, b = (FIX / "lab" / f"{s}.Packages" for s in ("before", "after"))
        for args in [("compare", a, b, "unknown"), ("compare", a, b, "workbench", "--batch", "bad")]:
            self.assertEqual(cli(*args).returncode, 2)
        obj = json.loads(cli("compare", a, b, "old-bug").stdout)
        self.assertEqual((obj["status"], obj["minimal_failures"]), ("initially-broken", []))
        with self.assertRaisesRegex(ValueError, "limit"):
            analyze({}, {}, "xx", [str(i) for i in range(13)], False)

    def test_repair_and_old_witness(self):
        a, b = (FIX / "real" / f"{s}.Packages" for s in ("bookworm", "trixie"))
        obj = json.loads(cli("compare", a, b, "liblzma-dev", "--batch", "liblzma5", "liblzma-dev").stdout)
        for cause in obj["minimal_failures"]:
            expected = sorted(set(obj["batch"]) - set(cause["apply"]))
            repair, = cause["minimal_forward_repairs"]
            self.assertEqual(repair["apply_additional"], expected)
            self.assertTrue(obj["subsets"][repair["restored_mask"]]["ok"])
            issue, = cause["baseline_witness_issues"]
            self.assertEqual((issue["kind"], issue["package"]), ("dependency", "liblzma-dev"))
            self.assertEqual(issue["current_offers"][0]["name"], "liblzma5")
        a, b = (FIX / "lab" / f"{s}.Packages" for s in ("before", "after"))
        obj = json.loads(cli("compare", a, b, "workbench").stdout)
        for case in obj["minimal_failures"]:
            mask = case["mask"]
            good = {r["mask"] ^ mask for r in obj["subsets"] if r["ok"] and r["mask"] & mask == mask}
            expected = {r for r in good if not any(q != r and q & r == q for q in good)}
            self.assertEqual(expected, {r["extra_mask"] for r in case["minimal_forward_repairs"]})
            self.assertTrue(case["baseline_witness_issues"])

    def test_add_remove(self):
        a, b = parse(stanza("aa")), parse(stanza("bb"))
        self.assertEqual(changed(a, b), ["aa", "bb"])
        self.assertEqual(analyze(a, b, "aa", ["aa", "bb"], False)["minimal_failures"][0]["apply"], ["aa"])
        self.assertEqual(analyze(a, b, "bb", ["aa", "bb"], False)["status"], "repaired")


if __name__ == "__main__":
    unittest.main()
