import unittest
from pathlib import Path
from copy import deepcopy

from fontTools.ttLib import TTFont
from ascenderscope import audit, encoding_labels

class EncodingTest(unittest.TestCase):
    def test_windows_symbol_is_distinct_from_unicode_alias(self):
        with TTFont(Path(__file__).parent / 'examples/adversary.ttf') as font:
            table = next(t for t in font['cmap'].tables if t.format == 4)
            symbol = deepcopy(table)
            symbol.platformID, symbol.platEncID = 3, 0
            symbol.cmap = {0x41: 'stack', 0xF042: 'deep.alt'}
            font['cmap'].tables = [symbol]
            labels, slots = encoding_labels(font)
            self.assertEqual(labels, {})
            self.assertEqual(slots['stack'], ['0x0041'])
            row = next(r for r in audit(font, 'win')['policies'][0]['findings'] if r['name'] == 'stack')
            self.assertEqual(row['codepoints'], [])
            self.assertEqual(row['windows_symbol_slots'], ['0x0041'])
            table.cmap = {0x45: 'stack'}
            font['cmap'].tables.append(table)
            labels, slots = encoding_labels(font)
            self.assertEqual(labels['stack'], ['U+0045'])
            self.assertEqual(slots['stack'], ['0x0041'])
