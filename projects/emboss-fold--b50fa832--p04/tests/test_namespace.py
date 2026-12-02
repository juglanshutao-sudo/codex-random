"""Roundtrip an extension that stores lexical QNames at different depths."""
from pathlib import Path
import tempfile
import unittest

from lxml import etree as ET
from embossfold import main, PEF

ROOT = Path(__file__).resolve().parents[1]


def annotated_workbook():
    text = (ROOT/"examples/workbook.pef").read_text()
    text = text.replace('<pef xmlns=', '<pef xmlns:typ="urn:root-type" xmlns:ed="urn:edition" xmlns=')
    text = text.replace('<volume rows="6" cols="8" rowgap="0"',
                        '<volume xmlns:typ="urn:volume-one" xmlns:alias="urn:edition" rows="6" cols="8" rowgap="0"')
    text = text.replace('<volume rows="6" cols="8" rowgap="1"',
                        '<volume xmlns:typ="urn:volume-two" rows="6" cols="8" rowgap="1"')
    text = text.replace('<section>', '<section ed:table="typ:Literary">')
    text = text.replace('<section duplex=', '<section xmlns:typ="urn:section" ed:table="typ:Simplex" duplex=')
    text = text.replace('<page rowgap="1">', '<page xmlns:typ="urn:page" ed:table="typ:Page" rowgap="1">')
    text = text.replace('<row rowgap="2">', '<row xmlns:typ="urn:row" ed:table="typ:Row" ed:alias="alias:Edition" rowgap="2">')
    return text


class NamespaceRoundTrip(unittest.TestCase):
    def test_pack_and_replace_ancestor_shadowing_aliases_and_rows(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            input_file = root/"annotated.pef"
            input_file.write_text(annotated_workbook())
            original = ET.parse(str(input_file))
            for mode, args in [('pack', ['--sheets-per-volume','5']),
                               ('replace', ['--sheet','1:1-4','--sheet','2:1'])]:
                with self.subTest(mode=mode):
                    job = root/mode
                    self.assertEqual(main([mode, str(input_file), '--out', str(job), *args]), 0)
                    written = ET.parse(str(job/'book.pef'))
                    old = [n for s in original.iter(PEF+'section') for n in s.iter()]
                    new = [n for s in written.iter(PEF+'section') for n in s.iter()]
                    self.assertEqual(len(old), len(new))
                    for before, after in zip(old, new):
                        self.assertEqual(after.tag, before.tag)
                        self.assertEqual(before.nsmap, after.nsmap)
                        for name, value in before.attrib.items():
                            self.assertEqual(after.get(name), value)
                            if name.startswith('{urn:edition}'):
                                prefix, local = value.split(':')
                                self.assertEqual((after.nsmap[prefix], local), (before.nsmap[prefix], local))
                        if before.tag == PEF+'row':
                            self.assertEqual(before.text, after.text)
