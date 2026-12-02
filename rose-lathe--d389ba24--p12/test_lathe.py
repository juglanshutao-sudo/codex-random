from fractions import Fraction
import json
import math
from pathlib import Path
import unittest
from xml.etree import ElementTree as ET

from lathe import Cut, render, trace

HERE = Path(__file__).parent


class Geometry(unittest.TestCase):
    def test_joint_cycle_and_alias(self):
        cut = Cut(1+3j, 12., ((Fraction(5,3), 1., 0.), (Fraction(7,2), 2., .5)))
        self.assertEqual(cut.turns, 6)
        vertices, bound = trace(cut, .01, 200_000)
        self.assertLess(abs(vertices[-1][1]-vertices[0][1]), 1e-10)
        for (a, x), (b, y) in zip(vertices, vertices[1:]):
            x = complex(round(x.real, 4), round(x.imag, 4))
            y = complex(round(y.real, 4), round(y.imag, 4))
            for s in (.1, .3, .5, .7, .9):
                t = a+s*(b-a)
                radius = 12+math.cos(5*t/3)+2*math.cos(7*t/2+.5)
                exact = 1+3j+radius*complex(math.cos(t), math.sin(t))
                self.assertLessEqual(abs(exact-((1-s)*x+s*y)), bound)

    def test_high_harmonic_not_flattened(self):
        points, _ = trace(Cut(0j, 9, ((Fraction(64), 2, 0),)), .04, 10000)
        self.assertGreater(len(points), 256)
        self.assertLess(min(abs(p) for _, p in points), 7.05)

    def test_example_files_match(self):
        for path in (HERE/"recipes").glob("*.json"):
            svg, rows = render(json.loads(path.read_text()))
            self.assertEqual(svg, (HERE/"prints"/(path.stem+".svg")).read_bytes())
            self.assertEqual(len(rows), len(ET.fromstring(svg).findall(".//{*}path")))

    def test_invalid_input(self):
        recipe = json.loads((HERE/"recipes/nocturne.json").read_text())
        for key, value in [('center', [2,2]), ('cams', None), ('radius', float('nan')), ('ink', 'url(#x)')]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                render(dict(recipe, groups=[dict(recipe['groups'][0], **{key:value})]))

    def test_bare_export(self):
        recipe = json.loads((HERE/"recipes/two-tides.json").read_text())
        root = ET.fromstring(render(recipe, bare=True)[0])
        self.assertIsNone(root.find('{*}rect'))
        self.assertEqual(root.attrib["width"], "180mm")


class Edition(unittest.TestCase):
    def test_rejected_export_preserves_previous_files(self):
        import subprocess
        import sys
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            svg = folder/'previous.svg'
            svg.write_bytes(b'old')
            for report in (folder/'missing'/'report.json', svg, folder):
                proc = subprocess.run([sys.executable, str(HERE/'lathe.py'), str(HERE/'recipes/two-tides.json'), str(svg), '--report',str(report)], capture_output=True)
                self.assertEqual(proc.returncode, 2)
                self.assertEqual(svg.read_bytes(), b'old')

    def test_replace_exception_rolls_back(self):
        from unittest.mock import patch
        import os
        import tempfile
        from lathe import publish
        with tempfile.TemporaryDirectory() as directory:
            first = Path(directory)/'old'
            second = Path(directory)/'second'
            first.write_bytes(b'previous')
            replace = os.replace
            def fail_second(src, dst):
                if dst == second:
                    raise OSError('simulated publish failure')
                return replace(src,dst)
            with patch('lathe.os.replace', side_effect=fail_second), self.assertRaises(OSError):
                publish([(first,b'new'), (second,b'report')])
            self.assertEqual(first.read_bytes(), b'previous')
            self.assertFalse(second.exists())
            self.assertEqual(list(first.parent.iterdir()), [first])

    def test_pen_order_roundtrip(self):
        import tempfile
        from proof import compare
        with tempfile.TemporaryDirectory() as directory:
            for recipe in (HERE/'recipes').glob('*.json'):
                pen = Path(directory)/'pen.svg'
                pen.write_bytes(render(json.loads(recipe.read_text()), bare=True, pen_order=True)[0])
                result = compare(HERE/'prints'/(recipe.stem+'.svg'), pen)
                self.assertLessEqual(result['edition']['same_group_lifts_mm'], result['baseline']['same_group_lifts_mm'])
