"""Regression for independently edited interaction limits in delivery ZIPs."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from audit import read_package

ROOT = Path(__file__).resolve().parents[1]
BANK = ROOT / 'examples/field-notes.zip'
GIFT = ROOT / 'examples/field-notes.gift'
Q = '{http://www.imsglobal.org/xsd/imsqtiasi_v3p0}'


class InteractionLimits(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.package = Path(tmp.name) / 'edited.zip'
        self.report = Path(tmp.name) / 'scores.csv'

    def edit(self, item, minimum, maximum):
        with ZipFile(BANK) as reader, ZipFile(self.package, 'w') as writer:
            for info in reader.infolist():
                data = reader.read(info)
                if info.filename == f'items/ITEM_{item:04d}.xml':
                    root = ET.fromstring(data)
                    interaction = root.find('.//' + Q + 'qti-choice-interaction')
                    for name, value in [('min-choices', minimum), ('max-choices', maximum)]:
                        if value is None:
                            interaction.attrib.pop(name, None)
                        else:
                            interaction.set(name, value)
                    data = ET.tostring(root, encoding='utf-8', xml_declaration=True)
                writer.writestr(info, data)

    def review(self):
        return subprocess.run([sys.executable, ROOT / 'press.py', 'review', GIFT, self.package,
                               '--responses', '-o', self.report], capture_output=True, text=True)

    def test_restricted_or_infeasible_does_not_publish_report(self):
        self.report.write_text('last verified')
        for item, low, high in [(2,'2','0'), (2,'1','4'), (2,'0','3'), (1,'1','1'),
                                (1,'2','1'), (2,'5','0'), (2,'-1','0'), (2,'0','1_0')]:
            with self.subTest(item=item, low=low, high=high):
                self.edit(item, low, high)
                result = self.review()
                self.assertEqual(result.returncode, 2, result.stdout)
                self.assertIn(f'ITEM_{item:04d}', result.stderr)
                self.assertEqual(self.report.read_text(), 'last verified')

    def test_explicit_full_limit_and_schema_defaults_are_equivalent(self):
        for item, low, high in [(2,'0','4'), (1,None,None)]:
            with self.subTest(item=item):
                self.edit(item, low, high)
                result = self.review()
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(self.report.read_bytes(), (ROOT/'evidence/responses.csv').read_bytes())

    def test_single_declaration_cannot_back_select_many_interaction(self):
        self.edit(1, '0', '0')
        with self.assertRaisesRegex(ValueError, 'ITEM_0001.*single'):
            read_package(self.package)

    def test_scoring_refuses_illegal_responses(self):
        item = read_package(BANK)[0][1]
        for choices in [('C1','C2'), ('C1','C1'), ('missing',)]:
            with self.subTest(choices=choices), self.assertRaises(ValueError):
                item.evaluate(choices)
        self.assertEqual(item.evaluate(()), (0, []))


if __name__ == '__main__':
    unittest.main()
