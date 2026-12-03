"""Check the normal CLI, its evidence and optional independent executions."""

import argparse
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent
REPORTS = ROOT / "examples/reports"
MAPPED = ROOT / "examples/mapped/reports"
MAPPED_SRC = ROOT / "examples/mapped/source"
DROP = ["--drop-test", "test_tariff.py::test_rate[night]", "--drop-test", "test_tariff.py::test_rate[storm]"]


def run(*args):
    return subprocess.run([sys.executable, "-B", str(ROOT / "run.py"), *map(str, args)],
                          capture_output=True, text=True, cwd=ROOT)


def load(path):
    return json.loads(Path(path).read_bytes())


class Check(unittest.TestCase):
    def result(self, *args, code=0):
        proc = run(*args, "--json")
        self.assertEqual(proc.returncode, code, proc.stderr)
        return json.loads(proc.stdout)

    def test_actual_after_removal(self):
        result = self.result("impact", REPORTS / "west.json", REPORTS / "east.json", *DROP,
                             "--fail-on-loss", code=1)
        rows = result["files"]["tariff.py"]["lines"]
        by_state = {state: {r["line"] for r in rows if r["state"] == state}
                    for state in ("lost", "never", "surviving")}
        after = load(REPORTS / "retained.json")["files"]["tariff.py"]
        before = load(REPORTS / "full.json")["files"]["tariff.py"]
        self.assertEqual(by_state["never"], set(before["missing_lines"]))
        self.assertEqual(by_state["lost"], set(after["missing_lines"]) - set(before["missing_lines"]))
        self.assertEqual(by_state["surviving"], set(after["executed_lines"]) - set(after["excluded_lines"]))
        self.assertEqual(by_state["lost"], {4, 6})
        self.assertEqual(result["totals"], {"lost": 2, "never": 2, "surviving": 9})
        by_n = {r["line"]: r for r in rows}
        self.assertEqual(set(by_n[4]["removed"]), {node + "|run" for node in DROP[1::2]})
        self.assertEqual(by_n[2]["remaining"], {"test_tariff.py::test_staff|run": ["R2"]})
        self.assertEqual(by_n[1]["remaining"], {"": ["R1", "R2"]})
        single = self.result("impact", REPORTS / "full.json", *DROP)
        self.assertEqual([(r["line"], r["state"]) for r in single["files"]["tariff.py"]["lines"]],
                         [(r["line"], r["state"]) for r in rows])

    def test_lookup_and_empty_context(self):
        names = self.result("list", REPORTS / "full.json")
        self.assertEqual(names[0], {"name": "", "statements": 2})
        stripped = self.result("impact", REPORTS / "full.json", "--drop", "")
        self.assertEqual(stripped["totals"]["lost"], 2)
        self.assertEqual(self.result("impact", REPORTS / "full.json", "--fail-on-loss")["totals"]["lost"], 0)

    def test_failure_keeps_previous_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "audit.json"
            target.write_text("prior result\n")
            proc = run("impact", REPORTS / "full.json", "--drop", "typo", "-o", target)
            self.assertEqual(proc.returncode, 2)
            self.assertIn("unknown context", proc.stderr)
            self.assertEqual(target.read_text(), "prior result\n")
            source = Path(tmp) / "full.json"
            source.write_bytes((REPORTS / "full.json").read_bytes())
            old = source.read_bytes()
            alias = Path(tmp) / "alias.json"
            alias.symlink_to(source)
            self.assertEqual(run("impact", source, "-o", alias).returncode, 2)
            self.assertEqual(old, source.read_bytes())
            self.assertEqual(run("impact", source, "-o", target).returncode, 0)
            self.assertIn("surviving 11", target.read_text())

    def test_bad_evidence_and_absence(self):
        original = load(REPORTS / "west.json")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.json"
            def changed(fn):
                data = copy.deepcopy(original)
                fn(data)
                path.write_text(json.dumps(data))
                return run("impact", path, REPORTS / "west.json")
            for fn, error in (
                (lambda d: d["meta"].update(show_contexts=False), "--show-contexts"),
                (lambda d: d["files"]["tariff.py"]["contexts"].pop("4"), "without witnesses"),
                (lambda d: d["files"]["tariff.py"]["contexts"].update({"42": ["x"]}), "physical"),
                (lambda d: d["files"]["tariff.py"]["missing_lines"].append(4), "overlap"),
            ):
                proc = changed(fn)
                self.assertEqual(proc.returncode, 2)
                self.assertIn(error, proc.stderr)
            def drift(d):
                d["files"]["tariff.py"]["missing_lines"][0] = 80
            self.assertIn("incompatible", changed(drift).stderr)
            changed(lambda d: d["files"].clear())
            row = self.result("impact", path, REPORTS / "west.json")["files"]["tariff.py"]
            self.assertEqual(row["absent_from"], ["R1"])
            self.assertEqual(row["measured_in"], ["R2"])
            path.write_text('{"meta":{},"meta":{}}')
            self.assertIn("duplicate JSON key", run("impact", path).stderr)


    def test_archived_physical_evidence(self):
        result = load(ROOT / "evidence/mapped.json")
        original = ROOT / "examples/mapped/reports"
        full = load(original / "all.json")["files"]["rates.py"]
        after = load(original / "retained.json")["files"]["rates.py"]
        rows = {row["line"]: row for row in result["files"]["rates.py"]["lines"]}
        self.assertNotIn(1, rows)
        self.assertEqual({n for n, row in rows.items() if row["state"] == "lost"},
                         set(after["missing_lines"]) - set(full["missing_lines"]))
        self.assertEqual(rows[13]["physical_contexts"]["R2"], {"13": ["drop"], "14": ["drop"], "15": ["drop"]})
        for entry in result["reports"]:
            import hashlib
            self.assertEqual(entry["sha256"], hashlib.sha256((ROOT / entry["path"]).read_bytes()).hexdigest())

    def require_mapper(self):
        try:
            import coverage
        except ImportError:
            self.skipTest("install coverage==7.12.0 for live source-mapping tests")
        lock = load(MAPPED / "capture.lock.json")
        if coverage.__version__ != "7.12.0" or lock["interpreter"] != [sys.implementation.name, *sys.version_info[:2]]:
            self.skipTest("use the capture interpreter and coverage.py 7.12.0, or recollect with --fresh")

    def test_physical_mapping_against_new_execution(self):
        self.require_mapper()
        opts = ["--source-root", MAPPED_SRC, "--source-lock", MAPPED / "capture.lock.json", "--drop", "drop"]
        split = self.result("impact", MAPPED / "local.json", MAPPED / "express.json", *opts)
        single = self.result("impact", MAPPED / "all.json", *opts)
        full = load(MAPPED / "all.json")["files"]["rates.py"]
        after = load(MAPPED / "retained.json")["files"]["rates.py"]
        validated = {n for n in after["executed_lines"] if n != 1}
        for result in (split, single):
            rows = result["files"]["rates.py"]["lines"]
            self.assertEqual({r["line"] for r in rows if r["state"] == "surviving"}, validated)
            self.assertEqual({r["line"] for r in rows if r["state"] == "lost"},
                             set(after["missing_lines"]) - set(full["missing_lines"]))
            self.assertEqual({r["line"] for r in rows if r["state"] == "never"}, set(full["missing_lines"]))
            self.assertEqual(len(rows), full["summary"]["num_statements"])
            self.assertEqual(result["totals"], {"lost": 1, "surviving": 5, "never": 1})
        by_n = {r["line"]: r for r in split["files"]["rates.py"]["lines"]}
        self.assertEqual(by_n[8]["physical_contexts"]["R2"]["10"], ["drop"])
        self.assertEqual(by_n[8]["remaining"], {"keep": ["R1"]})
        self.assertIn("physical context lines", run("impact", MAPPED / "all.json").stderr)

    def test_source_mismatch_and_path_protection(self):
        self.require_mapper()
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            source = folder / "rates.py"
            source.write_bytes((MAPPED_SRC / "rates.py").read_bytes())
            report = folder / "all.json"
            report.write_bytes((MAPPED / "all.json").read_bytes())
            lock = folder / "context-remnant.lock.json"
            lock.write_bytes((MAPPED / "capture.lock.json").read_bytes())
            args = ["impact", report, "--source-root", folder]
            alias = folder / "alias"
            alias.hardlink_to(source)
            for forbidden in (source, alias, report, lock):
                self.assertEqual(run(*args, "-o", forbidden).returncode, 2)
            stable = folder / "prior.json"
            stable.write_text("PRIOR")
            source.write_bytes(source.read_bytes().replace(b"else 8", b"else 9"))
            failure = run(*args, "-o", stable)
            self.assertEqual(failure.returncode, 2)
            self.assertIn("source SHA-256 mismatch", failure.stderr)
            source.write_bytes((MAPPED_SRC / "rates.py").read_bytes())
            report.write_bytes(report.read_bytes() + b"\n")
            self.assertIn("report bytes", run(*args, "-o", stable).stderr)
            self.assertEqual(stable.read_text(), "PRIOR")
            self.assertIn("destination exists", run("pin", report, "--source-root", folder).stderr)
            lock.unlink()
            self.assertIn("missing capture-time", run(*args).stderr)
            original = load(report)
            for name in ("../escape.py", "/untrusted.py", "C:/outside.py", "alias.py"):
                doc = dict(original, files={name: original["files"]["rates.py"]})
                report.write_text(json.dumps(doc))
                # A valid file behind a symlink still must be confined to the declared root.
                if name == "alias.py":
                    (folder / name).symlink_to(MAPPED_SRC / "rates.py")
                proc = run("pin", report, "--source-root", folder)
                self.assertEqual(proc.returncode, 2)
                self.assertFalse(lock.exists())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fresh", action="store_true", help="recollect four reports using coverage.py")
    args = parser.parse_args()
    if args.fresh:
        try:
            import coverage
        except ImportError:
            parser.error("--fresh requires coverage==7.12.0")
        if coverage.__version__ != "7.12.0":
            parser.error("--fresh requires coverage==7.12.0")
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run([sys.executable, "-B", str(ROOT / "examples/capture.py"), tmp], check=True)
            REPORTS = Path(tmp)
            MAPPED = REPORTS / "mapped"
            subprocess.run([sys.executable, "-B", str(ROOT / "examples/mapped/capture.py"), str(MAPPED)], check=True)
            ok = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Check)).wasSuccessful()
    else:
        ok = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Check)).wasSuccessful()
    raise SystemExit(0 if ok else 1)
