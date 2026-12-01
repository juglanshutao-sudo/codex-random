from pathlib import Path
import unittest
from xml.etree import ElementTree as ET

BASE = Path(__file__).resolve().parents[1]


class PublishedScores(unittest.TestCase):
    def test_two_whole_notes_form_two_matching_cross_bar_chains(self):
        from ledger import audit
        report = audit(ET.parse(BASE / 'examples/33b-Spanners-Tie.xml').getroot())
        self.assertEqual([(c['channel'], c['notes'], c['status']) for c in report['chains']], [
            ('sound', ['P1/m1/n1', 'P1/m2/n1'], 'closed'),
            ('print', ['P1/m1/n1', 'P1/m2/n1'], 'closed'),
        ])
        self.assertEqual(report['findings'], [])
