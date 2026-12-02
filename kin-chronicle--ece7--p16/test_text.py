import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from chronicle import audit

ROOT = Path(__file__).resolve().parent
CONTENT = ("0 @P@ INDI\n1 BIRT\n2 DATE 1900\n2 SOUR @S@\n3 PAGE @@一\t卷\u2028甲  \n"
           "4 CONT\n4 CONT @@九\u2029乙\n1 DEAT\n2 DATE 1800")


class PhysicalLines(unittest.TestCase):
    def test_file_and_stdin(self):
        for ending in ("\n", "\r", "\r\n"):
            with self.subTest(ending=repr(ending)), tempfile.TemporaryDirectory() as tmp:
                data = ("\ufeff"+CONTENT.replace("\n", ending)).encode()
                filename = Path(tmp)/"text.ged"
                filename.write_bytes(data)
                results = []
                for name in ("-", str(filename)):
                    run = subprocess.run([sys.executable, "-B", str(ROOT/"chronicle.py"), name, "--json"],
                                         input=data, capture_output=True)
                    self.assertEqual(run.returncode, 0, run.stderr)
                    results.append(json.loads(run.stdout))
                self.assertEqual(*results)
                r = results[0]
                citation = r["events"]["@P@.BIRT"]["assertions"][0]["sources"][0]
                self.assertEqual(citation["pages"], ["@一\t卷\u2028甲  \n\n@九\u2029乙"])
                self.assertEqual(citation["page_lines"], [[5, 6, 7]])
                self.assertEqual(r["events"]["@P@.DEAT"]["assertions"][0]["date_line"], 9)

    def test_banned_characters_at_physical_line(self):
        for c in ("\0", "\x0b", "\x0c", "\x1f", "\x7f", "\x85", "\ud800", "\ufffe", "\uffff"):
            with self.subTest(c=repr(c)), self.assertRaisesRegex(ValueError, "L5"):
                audit(CONTENT.replace("一", c))
