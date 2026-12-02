"""Check extracted objects from an actual PDF page (Poppler required for verification)."""
from pathlib import Path
import json
import re
import subprocess
from tempfile import TemporaryDirectory
import unittest
import xml.etree.ElementTree as ET

from edition import print_edition
from spore import Board


class PrintAndPlay(unittest.TestCase):
    def test_reviewer_board(self):
        b = Board(json.loads(Path('evidence/long-play.json').read_text()))
        moves = 'D1 E1 E2 D2 C2 B2 B3 A3 A4 B4 C4 C3 D3 E3 D4 E4'.split()
        self.assertTrue(b.replay([b.index(c) for c in moves])['won'])
        with TemporaryDirectory() as d:
            path = Path(d)/'sheet.pdf'
            print_edition([b], path)
            xml = subprocess.check_output(['pdftotext','-bbox',str(path),'-'])
        root = ET.fromstring(xml)
        pages = root.findall('.//{*}page')
        self.assertEqual(len(pages), 1)
        words = pages[0].findall('.//{*}word')
        title = next(w for w in words if w.text == 'W'*42)
        self.assertLess(float(title.attrib['xMax']), 551)
        lower = [w for w in words if float(w.attrib['yMin']) > 650 and
                 re.fullmatch(r'[0-9]+', w.text or '')]
        self.assertEqual([int(w.text) for w in lower], list(range(1,17)))

    def test_coaching(self):
        b = Board(json.loads(Path('campaign/02.json').read_text()))
        soft = b.hint([])
        self.assertLess(soft['winning_choices'],soft['legal_choices'])
        self.assertNotIn('move',soft)
        revealed = b.hint([],True)
        self.assertIn(revealed['move'], b.opening_report())
        self.assertTrue(b.opening_report()[revealed['move']])
        self.assertEqual(b.hint([b.index('A1')])['rewind_to_completed_turn'],0)
        self.assertEqual(b.hint(b.solve()),dict(status='won'))
