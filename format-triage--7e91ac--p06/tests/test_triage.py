import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "examples/accession.xml"
NS = "http://hul.harvard.edu/ois/xml/ns/jhove"


class Triage(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.out = self.tmp / "export"

    def cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT/"triage.py"), "-o", self.out, *args],
                              capture_output=True, text=True)

    def input(self, inside):
        p = self.tmp / "mock.xml"
        p.write_text(f'<jhove xmlns="{NS}">{inside}</jhove>', encoding="utf-8")
        return p

    def rows(self, table):
        with (self.out / table).open(encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f))

    def test_real_jhove(self):
        self.assertEqual(self.cli("--fail-on-review", SAMPLE).returncode, 1)
        summary = json.loads((self.out/"summary.json").read_text())
        self.assertEqual((summary["objects"], summary["review"], summary["pass"]), (3,2,1))
        issues = self.rows("messages.csv")
        self.assertEqual([x["offset"] for x in issues], ["11","12"])
        self.assertEqual(issues[0]["signature"], issues[1]["signature"])
        self.assertEqual(summary["groups"][0]["objects"], 2)
        self.assertEqual(self.cli(SAMPLE).returncode, 2)

    def test_scoping_and_counts(self):
        path = self.input('''<repInfo uri="collection/a,b"><reportingModule>X</reportingModule>
        <status>Well-Formed and valid</status><properties><status>bad</status></properties>
        <messages><message severity="warning">Check.</message>
        <message severity="warning">Check.</message>
        <message severity="info">Check.</message></messages></repInfo>
        <repInfo uri="empty"/>''')
        self.assertEqual(self.cli(path).returncode, 0)
        objects = self.rows("objects.csv")
        self.assertEqual(objects[0]["status"], "Well-Formed and valid")
        self.assertEqual([o["action"] for o in objects], ["review","review"])
        groups = json.loads((self.out/"summary.json").read_text())["groups"]
        self.assertEqual([(x["objects"],x["occurrences"]) for x in groups],[(1,2),(1,1)])
        self.assertEqual(objects[0]["uri"], "collection/a,b")

    def test_queue_and_reasons_without_diagnostics(self):
        path = self.input('<repInfo uri="orphan.jp2"><reportingModule>JPEG2000-hul</reportingModule>'
                          '<status>Not well-formed</status></repInfo><repInfo uri="fallback.bin">'
                          '<reportingModule>BYTESTREAM</reportingModule><status>Well-Formed and valid'
                          '</status></repInfo><repInfo uri="unknown"/>')
        self.assertEqual(self.cli("--fail-on-review", path).returncode, 1)
        summary = json.loads((self.out/"summary.json").read_text())
        self.assertEqual(summary["groups"], [])
        self.assertEqual(summary["review_reason_counts"], {"status_requires_review": 1,
                         "generic_module": 1, "missing_status": 1, "missing_module": 1})
        self.assertEqual([(r["uri"], r["review_reasons"]) for r in self.rows("review-queue.csv")],
                         [("orphan.jp2", "status_requires_review"), ("fallback.bin", "generic_module"),
                          ("unknown", "missing_status|missing_module")])

    def test_late_error_publishes_nothing(self):
        broken = self.tmp/"broken.xml"
        broken.write_text(f'<jhove xmlns="{NS}"><repInfo/>')
        result = self.cli(SAMPLE, broken)
        self.assertEqual(result.returncode, 2)
        self.assertIn("line", result.stderr)
        self.assertFalse(self.out.exists())

    def test_wrong_namespace_empty_or_doctype(self):
        path = self.tmp/"bad.xml"
        for xml in ('<jhove><repInfo/></jhove>', f'<jhove xmlns="{NS}"><audit/></jhove>',
                    f'<!DOCTYPE jhove><jhove xmlns="{NS}"><repInfo/></jhove>'):
            path.write_text(xml)
            self.assertEqual(self.cli(path).returncode, 2)
            self.assertFalse(self.out.exists())

    def test_distinct_reports_same_uri(self):
        copy = self.tmp/"copy.xml"
        copy.write_bytes(SAMPLE.read_bytes())
        self.assertEqual(self.cli(SAMPLE,copy).returncode, 0)
        rows = self.rows("objects.csv")
        self.assertEqual(len({(r["report"],r["ordinal"]) for r in rows}), 6)

if __name__ == "__main__":
    unittest.main()
