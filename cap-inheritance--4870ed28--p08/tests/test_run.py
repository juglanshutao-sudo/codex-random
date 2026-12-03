import json
import os
import shlex
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
BEFORE = ROOT / "examples/before.ti"
AFTER = ROOT / "examples/after.ti"


class TerminalTests(unittest.TestCase):
    def cli(self, a, b, *args, success=True):
        p = subprocess.run([sys.executable, "-B", str(ROOT / "run.py"), str(a),
                            str(b), "--json", *args], text=True, capture_output=True)
        self.assertEqual(p.returncode, 0 if success else 2, p.stderr)
        if success:
            return json.loads(p.stdout)
        self.assertEqual(p.stdout, "")
        self.assertNotIn("Traceback", p.stderr)
        return p.stderr

    def inputs(self, a, b, *options, **kwargs):
        with tempfile.TemporaryDirectory() as d:
            left, right = Path(d) / "before", Path(d) / "after"
            left.write_text(a)
            right.write_text(b)
            return self.cli(left, right, *options, **kwargs)

    def test_catalog_diff_and_masks(self):
        report = self.cli(BEFORE, AFTER)
        rows = {r["name"]: r for r in report["terminals"]}
        self.assertEqual(rows["ci-kiosk"]["changes"], {})
        self.assertEqual(rows["ci-site"]["changes"], {"bel": ["^G", None], "cols": [80, 132]})
        self.assertEqual(rows["ci-old"]["status"], "removed")
        self.assertEqual(rows["ci-new"]["status"], "added")
        self.assertEqual(report["source_context"]["before"]["ci-kiosk"]["fields"]["bel"], "bel@")

    def test_missing_both_and_filter(self):
        r = self.cli(BEFORE, AFTER, "--term", "ci-site", "--cap", "notDefined")
        self.assertEqual(r["terminals"][0]["queried"]["notDefined"], [None, None])
        self.assertEqual(r["terminals"][0]["status"], "unchanged")

    def test_unknown_lookup_and_source(self):
        self.assertIn("两侧均无", self.cli(BEFORE, AFTER, "--term", "xterm", success=False))
        self.assertIn("after", self.cli(BEFORE, ROOT / "absent.ti", success=False))

    def test_no_host_fallback(self):
        r = self.inputs("mine|test entry,\n\tuse=xterm,\n", AFTER.read_text(), success=False)
        self.assertIn("use=xterm", r)

    def test_cycle_or_empty(self):
        cycle = "ci-a|entry a,\n use=ci-b,\nci-b|entry b,\n use=ci-a,\n"
        self.assertIn("before", self.inputs(cycle, AFTER.read_text(), success=False))
        self.assertIn("before", self.inputs("# no entries\n", AFTER.read_text(), success=False))

    def test_alias_retarget_equal_caps(self):
        a = "ci-a|active|desk a,\n cols#80,\nci-b|desk b,\n cols#80,\n"
        b = a.replace("|active|desk a", "|desk a").replace("|desk b", "|active|desk b")
        row = self.inputs(a, b, "--term", "active")["terminals"][0]
        self.assertEqual((row["status"], row["changes"]), ("retargeted", {}))

    def test_types_and_escaped_values(self):
        a = r"ci-a|a real entry," + "\n" + r" Flag, pairs#1, Cmd=\E\,x=@, Empty=," + "\n"
        b = a.replace("Flag,", "Flag#1,").replace("pairs#1", "pairs#0x10000").replace(r"\E\,x=@", r"\033\,x=@")
        row = self.inputs(a, b, "--cap", "Flag", "--cap", "pairs", "--cap", "Cmd",
                          "--cap", "Empty")["terminals"][0]
        self.assertEqual(row["changes"]["pairs"], [1, 65536])
        self.assertIs(type(row["changes"]["Flag"][0]), bool)
        self.assertIs(type(row["changes"]["Flag"][1]), int)
        self.assertNotIn("Cmd", row["changes"])
        self.assertEqual(row["queried"]["Empty"], ["", ""])

    def test_compiler_warning_reported(self):
        short = "ci-a|OneWord,\n cols#80,\n"
        report = self.inputs(short, short)
        self.assertIn("description field", report["diagnostics"]["before"][0])

    def test_multiple_use_precedence(self):
        src = ("ci-a|parent a,\n cols#80,\nci-b|parent b,\n cols#132,\n"
               "ci-c|station c,\n use=ci-a, use=ci-b,\n")
        rev = src.replace("use=ci-a, use=ci-b", "use=ci-b, use=ci-a")
        report = self.inputs(src, rev, "--term", "ci-c")
        self.assertEqual(report["terminals"][0]["changes"]["cols"], [80, 132])
        self.assertEqual(report["source_context"]["after"]["ci-c"]["uses"], ["ci-b", "ci-a"])

    def test_duplicate_alias_and_malformed_field(self):
        dup = "ci-a|lookup|parent a,\n am,\nci-b|lookup|parent b,\n am,\n"
        self.assertIn("before", self.inputs(dup, AFTER.read_text(), success=False))
        malformed = "ci-a|parent a,\n cols=bad,\n"
        self.assertIn("诊断", self.inputs(malformed, AFTER.read_text(), success=False))

    def test_selection_reads_only_unique_primary_names(self):
        # Record real executable invocations from the CLI, including its database side.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            log = root / "calls"
            infocmp = shutil.which("infocmp")
            proxy = root / "infocmp"
            proxy.write_text('#!/bin/sh\nprintf "%s %s\\n" "$5" "$6" >> ' + shlex.quote(str(log))
                             + '\nexec ' + shlex.quote(infocmp) + ' "$@"\n')
            proxy.chmod(0o755)
            env = {**os.environ, "PATH": str(root) + os.pathsep + os.environ["PATH"]}
            a, b = root / "before.ti", root / "after.ti"
            entries = [f"rr-{i}|serial unit {i},\n cols#{80+i},\n" for i in range(64)]
            a.write_text("".join(entries).replace("rr-0|", "rr-0|same|moving|"))
            b.write_text("".join(entries).replace("rr-0|", "rr-0|same|")
                         .replace("rr-1|", "rr-1|moving|").replace("cols#80", "cols#200"))

            def read(*names):
                log.write_text("")
                args = [sys.executable, "-B", ROOT / "run.py", a, b, "--json", "--explain", "--cap", "cols"]
                for name in names:
                    args.extend(["--term", name])
                native = subprocess.check_output(args, env=env, text=True)
                calls = []
                for line in log.read_text().splitlines():
                    path, name = line.rsplit(" ", 1)
                    calls.append((Path(path).parent.name, name))
                return json.loads(native), calls

            single, calls = read("rr-0", "same", "same")
            self.assertCountEqual(calls, [("before", "rr-0"), ("after", "rr-0")])
            self.assertEqual(single["terminals"][1]["changes"]["cols"], [80, 200])
            moved, calls = read("moving")
            self.assertCountEqual(calls, [("before", "rr-0"), ("after", "rr-1")])
            self.assertEqual(moved["terminals"][0]["status"], "retargeted")
            all_rows, calls = read()
            self.assertEqual(len(all_rows["terminals"]), 66)
            self.assertEqual(len(calls), 128)
            self.assertEqual(len(set(calls)), 128)

    def test_unselected_bad_parent_still_fails(self):
        src = "ci-good|good terminal,\n cols#80,\nci-bad|bad terminal,\n use=xterm,\n"
        self.assertIn("use=xterm", self.inputs(src, src, "--term", "ci-good", success=False))
        cycle = src.replace("use=xterm", "use=ci-bad")
        self.assertIn("tic 诊断", self.inputs(cycle, cycle, "--term", "ci-good", success=False))

    def test_trace_three_level_cancel_and_alias(self):
        dec = ROOT / "examples/dec"
        report = self.cli(dec / "before.ti", dec / "after.ti", "--term", "ci-locked",
                          "--term", "ci-desk", "--cap", "dch1", "--explain")
        desk, locked = report["terminals"]
        inherited = desk["explanations"]["dch1"]["after"]
        self.assertEqual(inherited["witnesses"][0]["path"], ["ci-station", "vt102"])
        traced = locked["explanations"]["dch1"]["after"]
        self.assertIsNone(traced["effective"])
        self.assertEqual(traced["kind"], "local_cancel")
        direct, behind = traced["witnesses"]
        self.assertEqual(direct["field"], "dch1@")
        self.assertEqual(behind["path"], ["ci-locked", "ci-station", "vt102"])
        self.assertEqual(behind["blocked_by"], "ci-locked")
        self.assertEqual(behind["field"], r"dch1=\E[P")

    def test_trace_shared_ancestor_with_open_and_blocked_paths(self):
        src = ("ci-base|ci-alias|parent data,\n cols#80,\nci-mask|mask terminal,\n"
               " cols#40, use=ci-alias,\nci-pass|pass terminal,\n use=ci-alias,\n"
               "ci-both|two parents,\n use=ci-mask, use=ci-pass,\n")
        report = self.inputs(src, src, "--term", "ci-both", "--cap", "cols", "--explain")
        trace = report["terminals"][0]["explanations"]["cols"]["before"]
        origins = {(w["path"][-1], w["blocked_by"]) for w in trace["witnesses"]}
        self.assertEqual(trace["effective"], 40)
        self.assertEqual(trace["kind"], "multiple")
        self.assertEqual(origins, {("ci-mask", None), ("ci-base", "ci-mask"), ("ci-base", None)})
        self.assertEqual(trace["witnesses"][1]["via"][-1], "ci-alias")

    def test_native_database_diff(self):
        a = ROOT / "examples/dec/before.ti"
        b = ROOT / "examples/dec/after.ti"
        report = self.cli(a, b, "--term", "ci-desk", "--term", "ci-locked")
        with tempfile.TemporaryDirectory() as d:
            dbs = [Path(d) / "a", Path(d) / "b"]
            for path, src in zip(dbs, (a, b)):
                path.mkdir()
                subprocess.run(["tic", "-x", "-o", path, src], check=True)
            for row in report["terminals"]:
                name = row["name"]
                native = subprocess.check_output(["infocmp", "-d", "-x", "-A", dbs[0],
                                                  "-B", dbs[1], name, name], text=True)
                diffs = {ln.strip().split(":", 1)[0] for ln in native.splitlines()
                         if ln.startswith("\t") and ":" in ln}
                self.assertEqual(diffs, set(row["changes"]))
            for cap, (_, value) in report["terminals"][0]["changes"].items():
                observed = []
                for db in dbs:
                    read = subprocess.run(["tput", "-T", "ci-desk", cap],
                                          env={**os.environ, "TERMINFO": str(db)},
                                          capture_output=True)
                    locked = subprocess.run(["tput", "-T", "ci-locked", cap],
                                            env={**os.environ, "TERMINFO": str(db)},
                                            capture_output=True)
                    self.assertEqual((locked.returncode, locked.stdout), (1, b""))
                    observed.append((read.returncode, read.stdout))
                self.assertEqual(observed, [(1, b""), (0, value.replace(r"\E", "\x1b").encode())])
        self.assertEqual(report["terminals"][0]["changes"]["dch1"], [None, r"\E[P"])


if __name__ == "__main__":
    unittest.main()
