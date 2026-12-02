import importlib.util
from pathlib import Path
import subprocess
import sys
import unittest
from reportlab.pdfbase.pdfmetrics import stringWidth

from exports import wrapped_lines

ROOT = Path(__file__).resolve().parents[1]


class LayoutTests(unittest.TestCase):
    def test_wrapping_keeps_original_printable_labels(self):
        for value in ("W"*64, '  Matte  gold <&> #4  ', ' WWW WWW '*7, 'M'*30+' '+'.'*30):
            for font, size, width in (("Helvetica", 10, 151), ("Times-Roman", 24, 380)):
                with self.subTest(value=value, font=font):
                    lines = wrapped_lines(value, font, size, width)
                    self.assertEqual("".join(lines), value)
                    self.assertTrue(all(stringWidth(s, font, size) <= width for s in lines))

    @unittest.skipUnless(importlib.util.find_spec("pymupdf"), "optional PyMuPDF export verifier")
    def test_full_palette_and_title_on_rendered_pages(self):
        probe = subprocess.run([sys.executable, str(ROOT/"docs/check_labels.py")],
                               capture_output=True, text=True)
        self.assertEqual(probe.returncode, 0, probe.stdout + probe.stderr)
