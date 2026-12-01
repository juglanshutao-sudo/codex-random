import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from shutil import copytree

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
import dwc_link as dw


class Audit(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.archive = copytree(BASE / "examples/estuary", self.base / "example")

    def cli(self, *args, code=0):
        proc = subprocess.run([sys.executable, str(BASE / "dwc_link.py"), *map(str,args)],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, code, proc.stderr)
        return proc.stdout

    def test_public_archive(self):
        rep = dw.audit(BASE / "examples/plazi-draposa.zip")
        self.assertEqual(rep["links"], {"ambiguous":4, "core":8, "duplicate_id":2, "linked":78, "missing_coreid":17})
        self.assertEqual(sum(r["file"] == "occurrences.txt" and r["link"] == "linked" for r in rep["rows"]), 47)

    def test_nested_zip_dialect(self):
        path = self.base / "nested.zip"
        with zipfile.ZipFile(path, "w") as z:
            for item in self.archive.iterdir():
                z.write(item, "payload/" + item.name)
        rep = dw.audit(path)
        self.assertEqual(rep["rows_with_issues"], 6)
        ext = rep["rows"][4]
        self.assertEqual(ext["lines"], [2,3])
        self.assertIn("café; blue\nwing", ext["values"].values())
        self.assertIn("HumanObservation", ext["values"].values())
        self.assertEqual(rep["core_index"]["E07"], ["t0.f0.r2", "t0.f0.r3"])
        self.assertEqual(rep["descriptor"], "payload/meta.xml")

    def test_decisions_and_trace(self):
        rep, review = self.base / "rep.json", self.base / "review.json"
        self.cli("audit", self.archive, "-o", rep, "--check", code=1)
        self.assertEqual(len(json.loads(self.cli("trace", rep, "E07"))["rows"]), 3)
        self.cli("review", rep, "-o", review)
        original = json.loads(review.read_text())
        original["entries"][0].update(decision="investigate", note="Compare field notebook.")
        review.write_text(json.dumps(original))
        output = self.cli("handoff", rep, review)
        self.assertEqual(output, self.cli("handoff", rep, review))
        self.assertEqual(json.loads(output)["decisions"]["investigate"], 1)
        (self.archive / "events.csv").write_bytes((self.archive / "events.csv").read_bytes() + b"Pier,E99\n")
        self.cli("audit", self.archive, "-o", rep)
        self.cli("handoff", rep, review, code=2)

    def test_missing_escape_and_in_place(self):
        with self.assertRaises(dw.InputError):
            dw.Archive.safe("../specimens.csv")
        self.cli("audit", self.archive, "-o", self.archive / "events.csv", code=2)
        (self.archive / "specimens.csv").unlink()
        self.cli("audit", self.archive, code=2)

    def test_malformed_record_atomic_output(self):
        out = self.base / "report.json"
        out.write_text("keep")
        (self.archive / "specimens.csv").write_text('head\n1;"oops')
        self.cli("audit", self.archive, "-o", out, code=2)
        self.assertEqual(out.read_text(), "keep")

    def test_ancillary_and_new_in_archive_output(self):
        metadata = self.archive / "eml.xml"
        metadata.write_bytes(b"<eml/>")
        self.cli("audit", self.archive, "-o", metadata, code=2)
        self.assertEqual(metadata.read_bytes(), b"<eml/>")
        report = self.archive / "new.json"
        self.cli("audit", self.archive, "-o", report)
        original = report.read_bytes()
        self.cli("audit", self.archive, "-o", report, code=2)
        self.assertEqual(report.read_bytes(), original)
        alias = self.archive / "metadata-link"
        alias.symlink_to(metadata)
        self.cli("audit", self.archive, "-o", alias, code=2)
        self.assertTrue(alias.is_symlink())

    def test_spelling_hints_leave_orphan_unlinked(self):
        with (self.archive / "events.csv").open("a", encoding="utf8") as fp:
            fp.write("North,Café\nSouth,CAFÉ\nPier,0012\n")
        ext = self.archive / "specimens.csv"
        ext.write_bytes(ext.read_bytes() + '5;check;cafe\u0301 \n6;check;12\n'.encode("utf8"))
        meta = self.archive / "meta.xml"
        meta.write_text(meta.read_text().replace('ISO-8859-1','UTF-8'))
        ext.write_bytes(ext.read_bytes().replace(b'caf\xe9;', 'café;'.encode()))
        rep = dw.audit(self.archive)
        routing = dw.handoff(rep, dw.worklist(rep))
        hints = {r["key"]: r for r in routing["entries"] if "orphan" in r["issues"]}
        self.assertEqual({h["key"] for h in hints["cafe\u0301 "]["spelling_hints"]}, {"Café", "CAFÉ"})
        self.assertEqual(hints["cafe\u0301 "]["candidates"], [])
        self.assertEqual(hints["12"]["spelling_hints"], [])
        self.assertEqual(hints["e01 "]["spelling_hints"][0]["core_rows"], ["t0.f0.r1"])
