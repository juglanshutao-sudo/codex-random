"""Independent sample-point oracle for three hand-drawn rectangles with a counter."""
import hashlib
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET
import sprig


GRAMMAR = '''title Trapping proof
paper 10 8 #ebe8d9
ink ochre #e8a63c
ink indigo #263e55
ink never #f00a43
shape slab M 0 0 L 5 0 L 5 5 L 0 5 Z
shape frame M 0 0 L 4 0 L 4 4 L 0 4 Z M 1 1 L 3 1 L 3 3 L 1 3 Z
start layer
rule layer 1
  mark slab ochre 1 1 0 1 1
  mark frame indigo 3 2 0 1 1
  mark slab ochre 6 4 0 .4 .4
'''


def sampled_fill(svg, x, y):
    # Oracle only implements the two rectangles above, positive diagonal frames.
    root = ET.parse(svg).getroot()
    fill = root.find('.//{*}rect[@id="stock"]').get('fill')
    for mark in root.findall('.//{*}use'):
        a, _, _, d, e, f = map(float, mark.get('transform')[7:-1].split())
        px, py = (x-e)/a, (y-f)/d
        shape = mark.get('{http://www.w3.org/1999/xlink}href')
        inside = (0 < px < 5 and 0 < py < 5) if shape == '#block-slab' else (
            0 < px < 4 and 0 < py < 4 and not (1 < px < 3 and 1 < py < 3))
        if inside:
            fill = mark.get('fill')
    return fill


class Separation(unittest.TestCase):
    def test_registered_positives_reconstruct_holes_and_overlaps(self):
        with tempfile.TemporaryDirectory() as td:
            source = Path(td)/'fixture.sprig'
            source.write_text(GRAMMAR)
            dest = Path(td)/'edition'
            book = sprig.edition(source, dest, [12], 32, 30000, separate=True)
            plate = book['plates'][0]
            inks = plate['separations']
            self.assertEqual([i['ink'] for i in inks], ['ochre','indigo'])
            proof_root = ET.parse(dest/plate['registration_proof']['file']).getroot()
            expected_marks = [e.get('d') for e in proof_root.findall('.//{*}g[@id="register"]/{*}path')]
            self.assertEqual(len(expected_marks),4)
            for ink in inks:
                svg = dest/ink['file']
                positive_root = ET.parse(svg).getroot()
                self.assertEqual(positive_root.get('viewBox'),'-5 -5 20 18')
                self.assertEqual(positive_root.get('width'),'20mm')
                self.assertEqual([e.get('d') for e in positive_root.findall('.//{*}g[@id="register"]/{*}path')], expected_marks)
                self.assertEqual(ink['sha256'],hashlib.sha256(svg.read_bytes()).hexdigest())
            for point, expected in [((.5,.5), '#ebe8d9'), ((2.5,1.5), '#e8a63c'),
                                    ((3.5,3.5), '#263e55'), ((4.5,3.5), '#e8a63c'),
                                    ((6.5,4.5), '#e8a63c')]:
                active = [i['rgb'] for i in inks if sampled_fill(dest/i['file'], *point) == '#000000']
                self.assertLessEqual(len(active), 1)
                self.assertEqual(active[0] if active else '#ebe8d9', expected)
                self.assertEqual(sampled_fill(dest/plate['file'], *point),expected)
