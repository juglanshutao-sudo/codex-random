import json
from pathlib import Path
import random
import tempfile
import unittest

from PIL import Image

from geometry import Geometry, row_pairs, weave, evaluate
from formats import parse_depth
from stereofold import main


class GeometryTests(unittest.TestCase):
    def test_projection(self):
        g = Geometry(25.4, 60, 300, 150, 300)
        self.assertEqual((g.separation(0), g.separation(1)), (30, 20))

    def test_step_occlusion_both_edges(self):
        pairs, hidden, clipped = row_pairs([30]*60 + [20]*40 + [30]*60, 0)
        self.assertEqual(hidden, set(range(55, 60)) | set(range(100, 105)))
        self.assertEqual(clipped, 30)
        self.assertEqual(len(pairs), 120)
        self.assertTrue(all(0 <= a < b < 160 for a, b in pairs))

    def test_row_ownership_and_seed(self):
        pairs, _, _ = row_pairs([12]*100, 0)
        self.assertEqual(weave(100, pairs, random.Random(4), 4),
                         weave(100, pairs, random.Random(4), 4))
        dots = weave(100, pairs, random.Random(9), 4)
        self.assertGreater(len(set(dots)), 1)
        self.assertTrue(all(dots[i] == dots[i-12] for i in range(12, 100)))

    def test_blank_and_noise_rejected(self):
        pairs, _, _ = row_pairs([12]*320, 0)
        for dots in (bytes(320), random.Random(3).randbytes(320)):
            matches, controls, ncontrols = evaluate(dots, pairs)
            self.assertFalse(matches == len(pairs) and controls/ncontrols < 0.9)


class PgmTests(unittest.TestCase):
    def test_p2_and_p5_big_endian(self):
        self.assertEqual(list(parse_depth(b'P2\n# map\n2 1\n999\n0 999\n').samples), [0, 999])
        self.assertEqual(list(parse_depth(b'P5\n2 1\n999\n\x00\x00\x03\xe7').samples), [0, 999])

    def test_binary_first_sample_is_not_header(self):
        for value in (10, 32, 35):
            self.assertEqual(list(parse_depth(b'P5\n1 1\n255\n' + bytes([value])).samples), [value])

    def test_invalid_files(self):
        for data in (b'P5\n2 1\n255\n\x00', b'P2\n1 1\n3\n4\n',
                     b'P2\n1 1\n5\n1 2\n', b'P5\n100000 100000\n255\n'):
            with self.assertRaises(ValueError):
                parse_depth(data)


class WorkflowTests(unittest.TestCase):
    def test_cli_reprint_and_verify(self):
        with tempfile.TemporaryDirectory() as tmp:
            wd = Path(tmp)
            src = wd / 'depth.pgm'
            src.write_bytes(b'P5\n320 40\n255\n'+bytes([0]*100 + [255]*120+[0]*100)*40)
            args = ['--seed', '53', '--dpi','72']
            self.assertEqual(main(['render',str(src),str(wd/'a'),*args]), 0)
            self.assertEqual(main(['render',str(src),str(wd/'b'),*args]), 0)
            for filename in ('art.png','sheet.pdf'):
                self.assertEqual((wd/'a'/filename).read_bytes(),(wd/'b'/filename).read_bytes())
            self.assertEqual(main(['verify',str(wd/'a')]),0)
            self.assertEqual(main(['render',str(src),str(wd/'a'),*args]),2)
            report = json.loads((wd/'a'/'report.json').read_text())
            self.assertGreater(report['diagnostics']['hidden_centers'], 0)
            Image.new('RGB',(320,40)).save(wd/'a'/'art.png')
            self.assertEqual(main(['verify',str(wd/'a')]),1)


if __name__ == '__main__':
    unittest.main()
