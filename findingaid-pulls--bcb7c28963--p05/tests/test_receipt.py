import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parents[1]
FIXTURE = HERE / "examples/accession-levels.xml"


def run(*args):
    return subprocess.run([sys.executable, "-B", str(HERE / "pulls.py"), *map(str, args)],
                          text=True, capture_output=True)


class WorksheetReplay(unittest.TestCase):
    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.addCleanup(self.work.cleanup)
        self.source = Path(self.work.name) / "inventory.xml"
        self.slip = Path(self.work.name) / "request.json"
        self.source.write_bytes(FIXTURE.read_bytes())
        result = run("pull", self.source, "air6", "--exact", "--format", "json", "-o", self.slip)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_replay_and_changed_xml(self):
        result = run("recheck", self.source, self.slip)
        self.assertEqual(result.returncode, 0)
        self.assertIn("WORKSHEET MATCHES", result.stdout)
        saved = self.slip.read_bytes()
        self.source.write_bytes(self.source.read_bytes().replace(b"1976-002", b"1997-015"))
        result = run("recheck", self.source, self.slip)
        self.assertEqual(result.returncode, 3)
        self.assertIn('saved "1976-002", current "1997-015"', result.stdout)
        self.assertIn("XML SHA-256: saved", result.stdout)
        self.assertEqual(self.slip.read_bytes(), saved)

    def test_modified_worksheet_stable_xml(self):
        data = json.loads(self.slip.read_text())
        data["pulls"][0]["locations"][0]["containers"][0]["indicator"] = "117"
        self.slip.write_text(json.dumps(data))
        result = run("recheck", self.source, self.slip)
        self.assertEqual(result.returncode, 3)
        self.assertIn('/containers/0/indicator: saved "117", current "007"', result.stdout)

    def test_policy_malformed_and_prior_version(self):
        data = json.loads(self.slip.read_text())
        data["receipt"]["exact"] = "false"
        self.slip.write_text(json.dumps(data))
        self.assertEqual(run("recheck", self.source, self.slip).returncode, 1)
        del data["receipt"]
        self.slip.write_text(json.dumps(data))
        self.assertIn("INVALID_RECEIPT", run("recheck", self.source, self.slip).stderr)
        self.slip.write_text('{"schema":1,"schema":2}')
        self.assertIn("Duplicate JSON", run("recheck", self.source, self.slip).stderr)

    def test_partial_replays_preserve_staff_review(self):
        source = HERE / "examples/needs-review.xml"
        self.assertEqual(run("pull", source, "@0", "--format", "json", "-o", self.slip).returncode, 2)
        result = run("recheck", source, self.slip)
        self.assertEqual(result.returncode, 2)
        self.assertIn("WORKSHEET MATCHES — REVIEW NEEDED", result.stdout)

    def test_container_lookup_crosses_reference_and_filters_source(self):
        source = HERE / "examples/harbor.xml"
        result = run("list", source, "--physical-id", "HSA0007")
        self.assertEqual(result.returncode, 0)
        self.assertEqual([line.split("\t")[1] for line in result.stdout.splitlines()[1:]],
                         ["posters", "letters", "proofs"])
        filtered = run("list", source, "--physical-id", "HSA0007", "--query", "I/2")
        self.assertEqual(len(filtered.stdout.splitlines()), 2)
        self.assertIn("Printer correspondence", filtered.stdout)
        other = run("list", source, "--physical-id", "HSA0088")
        self.assertIn("catalogues", other.stdout)
        self.assertNotIn("posters", other.stdout)

    def test_container_lookup_explicit_partial_result(self):
        result = run("list", HERE / "examples/needs-review.xml", "--physical-id", "Q-99")
        self.assertEqual(result.returncode, 2)
        self.assertIn("sound", result.stdout)
        self.assertIn("BROKEN_PARENT", result.stderr)
        self.assertNotIn("BROKEN_PARENT", result.stdout)
