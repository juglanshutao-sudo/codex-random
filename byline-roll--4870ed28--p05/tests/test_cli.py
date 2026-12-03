import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "examples"))
from make_repo import make_repo


class CLI(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.repo = self.base / "history with spaces"
        make_repo(self.repo)
        self.before = ROOT / "examples/before.mailmap"
        self.after = ROOT / "examples/after.mailmap"

    def run_cli(self, *extra, before=None, after=None, env=None):
        return subprocess.run([sys.executable, "-B", ROOT / "run.py", "--repo", self.repo,
                               "--before", before or self.before, "--after", after or self.after,
                               "--json", *extra], capture_output=True, text=True, env=env)

    def report(self, *args, **kwargs):
        proc = self.run_cli(*args, **kwargs)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout)

    def git(self, *args):
        return subprocess.check_output(["git", "-C", self.repo, *args], text=True).strip()

    def test_release_report_witnesses_and_shortlog(self):
        report = self.report()
        self.assertEqual((report["commits"], report["moved_commits"]), (7, 6))
        self.assertEqual([len(report[k]) for k in ("splits", "merges", "flows")], [1, 1, 5])
        self.assertEqual((report["before_authors"], report["after_authors"]), (4, 4))
        for column, path in [("before", self.before), ("after", self.after)]:
            (self.repo / ".mailmap").write_bytes(path.read_bytes())
            shortlog = self.git("shortlog", "-se", "HEAD")
            expected = {}
            for line in shortlog.splitlines():
                count, identity = line.split("\t", 1)
                expected[identity] = int(count)
            self.assertEqual(expected, {c["identity"]: c[column] for c in report["counts"] if c[column]})
            for e in report["flows"]:
                witness = self.git("show", "-s", "--format=%aN <%aE>", e["witness"])
                self.assertEqual(witness, e[column])
        self.assertEqual(self.report(), report)

    def test_restricted_and_empty_release(self):
        self.assertEqual(self.report("--rev", "r1..r2")["commits"], 4)
        report = self.report("--rev", "r1..r1")
        self.assertEqual((report["commits"], report["flows"]), (0, []))

    def test_annotated_tag_and_fixed_range(self):
        self.git("-c", "user.name=Reviewer", "-c", "user.email=rev@example.org",
                 "-c", "tag.gpgSign=false", "tag", "-a", "-m", "Release", "annotated", "r2")
        head, first = self.git("rev-parse", "r2"), self.git("rev-parse", "r1")
        report = self.report("--rev", "r1..annotated")
        self.assertEqual(report["commits"], 4)
        expected_walk = self.git("rev-list", "r1..annotated") + "\n"
        self.assertEqual(report["walk_sha256"], hashlib.sha256(expected_walk.encode()).hexdigest())
        self.assertEqual(set(report["resolved_revisions"]), {head, "^" + first})
        self.assertEqual(self.report("--rev", "annotated")["resolved_revisions"], [head])
        empty = self.report("--rev", "annotated..r2")
        self.assertEqual(empty["commits"], 0)
        self.assertEqual(empty["walk_sha256"], hashlib.sha256(b"").hexdigest())
        self.assertEqual(self.report("--rev", "r1~2^@")["commits"], 0)
        self.git("tag", "-f", "r1", "r2")
        self.assertEqual(self.report("--rev", "r1..annotated")["commits"], 0)
        self.assertEqual(self.git("rev-list", "--count", *report["resolved_revisions"]), "4")

    def test_refuses_noncommit_objects_at_either_end(self):
        blob = subprocess.check_output(["git", "-C", self.repo, "hash-object", "-w", "--stdin"],
                                       input=b"release notes").decode().strip()
        for expr in ("r2^{tree}", "r1..r2^{tree}", "r1^{tree}..r2", blob, blob + "..r2"):
            with self.subTest(expr=expr):
                proc = self.run_cli("--rev", expr)
                self.assertEqual(proc.returncode, 2)
                self.assertIn("commit", proc.stderr)
                self.assertEqual(proc.stdout, "")

    def test_swap_despite_zero_net_counts(self):
        empty, swapped = self.base / "empty", self.base / "swapped"
        empty.write_bytes(b"")
        swapped.write_text("Rin L. <rin@laptop.invalid> Mira <desk@example.org>\n"
                           "Mira <desk@example.org> <rin@laptop.invalid>\n")
        report = self.report(before=empty, after=swapped)
        self.assertTrue(all(row["net"] == 0 for row in report["counts"]))
        self.assertEqual(report["moved_commits"], 4)
        self.assertEqual(self.report(before=empty, after=empty)["moved_commits"], 0)

    def test_config_and_checkout_mapping_do_not_leak(self):
        baseline = self.report()
        poison = self.repo / ".mailmap"
        poison.write_text("Wrong <other@example.org> <casey@example.org>\n")
        self.git("config", "mailmap.file", str(poison))
        self.git("config", "log.showSignature", "true")
        env = dict(os.environ, GIT_DIR="/missing/byline", GIT_CONFIG_COUNT="1",
                   GIT_CONFIG_KEY_0="mailmap.file", GIT_CONFIG_VALUE_0=str(poison))
        self.assertEqual(self.report(env=env), baseline)

    def test_error_repair_and_retry(self):
        for proc in [self.run_cli("--rev", "absent"), self.run_cli("--rev=-p"),
                     self.run_cli(after=self.base / "missing")]:
            self.assertEqual(proc.returncode, 2)
            self.assertEqual(proc.stdout, "")
            self.assertTrue(proc.stderr.strip())
        repaired = self.base / "missing"
        repaired.write_bytes(self.after.read_bytes())
        self.assertEqual(self.report(after=repaired), self.report())

    def test_many_to_many_with_stationary_edge(self):
        left, right = self.base / "left", self.base / "right"
        desk = "D <d@example.org>"
        left.write_text(f"{desk} <desk@example.org>\n")
        right.write_text(f"{desk} Mira <desk@example.org>\n"
                         f"{desk} <rin@office.invalid>\n")
        report = self.report(before=left, after=right)
        self.assertIn(desk, report["merges"])
        self.assertIn(desk, report["splits"])
        self.assertTrue(any(e["before"] == e["after"] == desk for e in report["flows"]))


if __name__ == "__main__":
    unittest.main()
