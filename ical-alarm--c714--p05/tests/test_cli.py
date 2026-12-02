import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "examples"


def calendar(events):
    return ("BEGIN:VCALENDAR\nVERSION:2.0\nPRODID:-//Audit//Tests//EN\n" +
            events + "END:VCALENDAR\n").encode()


def event(body, uid="one"):
    return f"BEGIN:VEVENT\nUID:{uid}\nDTSTAMP:20250101T000000Z\n{body}END:VEVENT\n"


def alarm(trigger, extra=""):
    return f"BEGIN:VALARM\nACTION:DISPLAY\nDESCRIPTION:test\n{trigger}\n{extra}END:VALARM\n"


class Cli(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.dir = Path(td.name)
        self.before, self.after = self.dir / "before.ics", self.dir / "after.ics"

    def run_audit(self, *args):
        return subprocess.run([sys.executable, "-B", str(ROOT / "alarm_audit.py"),
                               str(self.before), str(self.after), *map(str, args)],
                              capture_output=True, text=True)

    def sample(self, a, b=None):
        self.before.write_bytes(calendar(a))
        self.after.write_bytes(calendar(a if b is None else b))

    def test_demo_json_roundtrip(self):
        self.before, self.after = DEMO / "before.ics", DEMO / "after.ics"
        report_path = self.dir / "audit.json"
        proc = self.run_audit("--format", "json", "--check", "-o", report_path)
        self.assertEqual(proc.returncode, 1, proc.stderr)
        result = json.loads(report_path.read_text())
        self.assertEqual(result["totals"], dict(events_compared=4, events_changed=4,
                         events_excluded=0, kept=2, lost=5, added=1))
        cutover = result["events"][0]
        self.assertEqual([r["utc"] for r in cutover["lost"]],
                         ["2025-03-08T14:00:00Z", "2025-03-09T13:57:00Z", "2025-03-09T13:59:00Z"])
        self.assertEqual(result["events"][1]["lost"][0]["count"], 1)

    def test_exclusion_protects_peer(self):
        a = event("DTSTART:20250301T070000Z\n" + alarm("TRIGGER:-PT1M"))
        self.sample(a, a.replace("END:VEVENT", "RRULE:FREQ=DAILY\nEND:VEVENT"))
        p = self.run_audit("--check", "--format", "json")
        self.assertEqual(p.returncode, 3)
        d = json.loads(p.stdout)
        self.assertEqual(d["events"], [])
        self.assertEqual(d["totals"]["lost"], 0)
        self.assertEqual(d["exclusions"][0]["uid"], "one")

    def test_floating_and_date_zone(self):
        self.sample(event("DTSTART;VALUE=DATE:20250410\nDURATION:P1D\n" +
                          alarm("TRIGGER;RELATED=END:-PT2H")))
        self.assertEqual(self.run_audit("--check").returncode, 3)
        p = self.run_audit("--before-zone", "Asia/Tokyo", "--after-zone", "Asia/Tokyo", "--check")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("2025-04-10T13:00:00Z", p.stdout)

    def test_byte_fold_and_quoted_colon(self):
        data = calendar(event("SUMMARY;ALTREP=\"cid:note@example.invalid\":Café\n"
                              "DTSTART:20250105T120000Z\n"))
        data = data.replace(b'\xc3\xa9', b'\xc3\r\n \xa9')
        self.before.write_bytes(data)
        self.after.write_bytes(data)
        p = self.run_audit("--check")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("Café", p.stdout)

    def test_error_leaves_old_report(self):
        report = self.dir / "existing"
        report.write_text("preserved")
        for mistake in [alarm("TRIGGER;RELATED=END:-PT1M"),
                        alarm("TRIGGER:-PT5M", "REPEAT:2\n"),
                        alarm("TRIGGER;VALUE=DATE-TIME:20250104T110000"),
                        alarm("TRIGGER:-PT1M", "DURATION:PT1M\nREPEAT:100000\n")]:
            self.sample(event("DTSTART:20250105T120000Z\n" + mistake))
            p = self.run_audit("-o", report)
            self.assertEqual(p.returncode, 2)
            self.assertIn("VALARM", p.stderr)
            self.assertEqual(report.read_text(), "preserved")

    def test_duplicate_uid_and_output_collision(self):
        a = event("DTSTART:20250301T070000Z\n")
        self.sample(a + a)
        self.assertIn("duplicate UID", self.run_audit().stderr)
        self.sample(a)
        p = self.run_audit("-o", self.before)
        self.assertEqual(p.returncode, 2)
        self.assertEqual(self.before.read_bytes(), calendar(a))
