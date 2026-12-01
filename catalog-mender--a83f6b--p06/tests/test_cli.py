import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "examples/messages.pot"
LOCALE = ROOT / "examples/pl.po"

def cli(*args):
    return subprocess.run([sys.executable, "-B", str(ROOT / "catalog_mender.py"), *args],
                          capture_output=True, text=True)

class CatalogCLI(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dest = Path(self.temp.name) / "out.po"

    def test_refresh_and_worklist(self):
        run = cli("refresh", SOURCE, LOCALE, "-o", self.dest)
        self.assertEqual(run.returncode, 0, run.stderr)
        text = self.dest.read_text()
        for expected in ('msgstr "Otwarte"', 'msgstr "Otwórz"', '#: ui/status.py:18',
                         '# Stan zgłoszenia.', '#| msgid "Send to archive"',
                         '#~ msgstr[2] "Wyników"', '#~ msgstr "Wycisz alert"'):
            self.assertIn(expected, text)
        self.assertNotIn("old.py:", text)
        audit = cli("audit", self.dest, "--json")
        self.assertEqual(audit.returncode, 1, audit.stderr)
        report = json.loads(audit.stdout)
        self.assertEqual(report["summary"], {"active":6, "ready":2, "blocked":4, "obsolete":2})
        issues = {i["msgid"]:i for i in report["items"]}
        self.assertEqual(issues["Shelf"]["missing"], [1])
        self.assertEqual(issues["Archive"]["issues"], ["fuzzy"])
        self.assertEqual(issues["One result"]["missing"], [0,1,2])
        self.assertEqual(issues["Preferences"]["references"], ["ui/menu.py:8"])
        other = self.dest.with_suffix(".second")
        self.assertEqual(cli("refresh", SOURCE, self.dest, "-o", other).returncode, 0)
        self.assertEqual(other.read_bytes(), self.dest.read_bytes())

    def test_invalid_input_preserves_existing_result(self):
        bad = self.dest.with_suffix(".bad")
        bad.write_text(LOCALE.read_text() + '\nmsgid "Open new"\nmsgstr "oops\n')
        self.dest.write_text("old output")
        run = cli("refresh", SOURCE, bad, "-o", self.dest)
        self.assertEqual(run.returncode, 2)
        self.assertIn(str(bad), run.stderr)
        self.assertEqual(self.dest.read_text(), "old output")

    def test_ready_and_alias(self):
        po = self.dest.with_suffix(".ready")
        po.write_text('msgid ""\nmsgstr "Language: pl\\n"\n\nmsgid "Stop"\nmsgstr "Stój"\n')
        report = cli("audit", po, "--json")
        self.assertEqual(report.returncode, 0, report.stderr)
        self.assertEqual(json.loads(report.stdout)["summary"]["ready"], 1)
        linked = self.dest
        linked.hardlink_to(po)
        original = po.read_bytes()
        self.assertEqual(cli("refresh", SOURCE, po, "-o", linked).returncode, 2)
        self.assertEqual(linked.read_bytes(), original)
