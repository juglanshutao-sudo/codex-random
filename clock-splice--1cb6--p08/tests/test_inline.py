from pathlib import Path
import sys
import unittest
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from clock_splice import Cue, InputError, map_inline, reconstruct


class InlineClockTest(unittest.TestCase):
    def test_adjacent_local_clocks_yield_one_caption(self):
        text, ledger = reconstruct(ROOT / 'examples/karaoke/index.m3u8')
        self.assertEqual(ledger['copies_removed'], 1)
        self.assertIn('潮<00:00:03.500>涨<00:00:04.500>了', text)

    def test_invalid_inline_sequence(self):
        for value in ('<00:00:00.000>', '<00:00:05.000>', '<00:00:04.000><00:00:03.000>'):
            with self.subTest(value=value), self.assertRaises(InputError):
                map_inline(Cue(0, 5000, None, '', value), 9000)
