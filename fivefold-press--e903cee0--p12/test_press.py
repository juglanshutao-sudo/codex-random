"""Coverage, reproducibility and print export regression checks."""
from collections import Counter
import csv
import json
import math
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest
import zipfile
from xml.etree import ElementTree as ET

from grid import STAR, Singular, area, cross, make_patch
from plates import EDITIONS, HEIGHT, INKS, SVG, WIDTH

ROOT=Path(__file__).resolve().parent


class Geometry(unittest.TestCase):
    def assert_coverage(self, tiles, width, height, edge):
        self.assertAlmostEqual(math.fsum(t.visible for t in tiles),width*height,places=5)
        edges=Counter()
        for t in tiles:
            corners=list(t.corners)
            expected=math.sin(math.radians(72 if t.thick else 36))*edge**2
            self.assertAlmostEqual(area(corners),expected,places=6)
            for a,b in zip(corners,corners[1:]+corners[:1]):
                self.assertAlmostEqual(abs(b-a),edge,places=7)
                ends=sorted((round(z.real,6),round(z.imag,6)) for z in (a,b))
                edges[tuple(ends)]+=1
        for (a,b),n in edges.items():
            if all(0 < x < width and 0 < y < height for x,y in (a,b)):
                self.assertEqual(n,2)
        # Independent coverage witness. Reject holes and coincident overlaps.
        rng=random.Random(9821)
        for _ in range(200):
            p=complex(rng.random()*width,rng.random()*height)
            owners=0
            for t in tiles:
                v=t.corners
                signs=[cross(b-a,p-a) for a,b in zip(v,v[1:]+v[:1])]
                if max(signs)<0 or min(signs)>0:
                    owners+=1
            self.assertEqual(owners,1)

    def test_crops(self):
        for d in EDITIONS.values():
            with self.subTest(d.title):
                tiles,phases,delta=make_patch(d.offsets,d.center,WIDTH,HEIGHT,d.edge)
                self.assertEqual(delta,0)
                self.assertEqual(phases,d.offsets)
                self.assert_coverage(tiles,WIDTH,HEIGHT,d.edge)
        far,_,_=make_patch(EDITIONS['samara'].offsets,10000-9876j,53,67,9)
        self.assert_coverage(far,53,67,9)

    def test_multiple_crossing(self):
        with self.assertRaises(Singular):
            make_patch((0.,)*5,0j,60,75,8)
        tiles,phases,delta=make_patch((0.,)*5,0j,60,75,8,True)
        self.assertGreater(delta,0.)
        self.assertAlmostEqual(sum(phases),0,places=14)
        again,_,_=make_patch(phases,0j,60,75,8)
        self.assertEqual(again,tiles)
        self.assert_coverage(tiles,60,75,8)


class PrintWorkflow(unittest.TestCase):
    def cli(self,*args):
        return subprocess.run([sys.executable,ROOT/'press.py',*args],capture_output=True,text=True)

    def test_shifted_neighbor_reaches_top_edge(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)/'crop'
            res=self.cli('soundings',dest,'--edge','5','--register','1','1')
            self.assertEqual(res.returncode,0,res.stderr)
            root=ET.parse(dest/'plate.svg').getroot()
            witness='f0--6_f1--9'
            self.assertIsNotNone(root.find(f".//*[@id='mark-{witness}']"))
            self.assertIsNone(root.find(f".//*[@id='{witness}']"))
            with (dest/'tiles.csv').open() as f:
                rows=list(csv.DictReader(f))
            self.assertNotIn(witness,{r['tile'] for r in rows})
            self.assertEqual(len(rows),2001)
            self.assertAlmostEqual(sum(float(r['visible_mm2']) for r in rows),WIDTH*HEIGHT,places=5)

    def test_locked_editions(self):
        with tempfile.TemporaryDirectory() as t:
            for name in EDITIONS:
                dest=Path(t)/name
                cmd=self.cli(name,dest)
                self.assertEqual(cmd.returncode,0,cmd.stderr)
                for f in ('plate.svg','tiles.csv','recipe.json'):
                    self.assertEqual((dest/f).read_bytes(),(ROOT/'editions'/name/f).read_bytes())
                svg=ET.parse(dest/'plate.svg').getroot()
                self.assertEqual((svg.get('width'),svg.get('height')),('210mm','297mm'))
                self.assertEqual(len(svg.findall(f'./{{{SVG}}}g[@{{{INKS}}}groupmode="layer"]')),4)
                ids={p.get('id') for p in svg.findall(f'.//{{{SVG}}}polygon')}
                with (dest/'tiles.csv').open() as fd:
                    rows=list(csv.DictReader(fd))
                self.assertEqual(ids,{r['tile'] for r in rows})
                self.assertAlmostEqual(sum(float(r['visible_mm2']) for r in rows),WIDTH*HEIGHT,places=6)

    def test_film_positives(self):
        with tempfile.TemporaryDirectory() as t:
            dest=Path(t)/'impression'
            res=self.cli('samara',dest,'--films')
            self.assertEqual(res.returncode,0,res.stderr)
            film_dir=dest/'films'
            inks=json.loads((film_dir/'inks.json').read_text())
            self.assertEqual(len(inks['films']),7)
            root=ET.parse(dest/'plate.svg').getroot()
            master={g.get('id'):g for g in root.findall(f'{{{SVG}}}g')}
            with zipfile.ZipFile(ROOT/'editions'/'samara-films.zip') as archive:
                for f in film_dir.iterdir():
                    self.assertEqual(f.read_bytes(),archive.read('samara-films/'+f.name))
            for film in inks['films']:
                mask=ET.parse(film_dir/film['file']).getroot()
                for ident,group in master.items():
                    copies=list(mask.find(f"./*[@id='{ident}']").iter())
                    elements=list(group.iter())
                    self.assertEqual(len(elements),len(copies))
                    for original,positive in zip(elements,copies):
                        for key,val in original.attrib.items():
                            if key in ('fill','stroke') and val.startswith('#'):
                                expect='black' if val==film['target_rgb'] else 'white'
                            else:
                                expect=val
                            self.assertEqual(positive.get(key),expect)
                guide=mask.find("./*[@id='film-guide']")
                self.assertEqual(len(guide.findall(f'{{{SVG}}}circle')),4)

    def test_ink_and_register_and_failures(self):
        with tempfile.TemporaryDirectory() as t:
            dest=Path(t)/'proof'
            for bad in (['--edge','nan'],['--offsets','0','0','0','0','.1'],
                        ['--offsets','0','0','0','0','0'],['--register','2','0']):
                res=self.cli('samara',dest,*bad)
                self.assertEqual(res.returncode,2)
                self.assertFalse(dest.exists())
            flags=['--palette','soundings','--register','1','-1','--offsets','0','0','0','0','0','--resolve']
            self.assertEqual(self.cli('samara',dest,*flags).returncode,0)
            recipe=json.loads((dest/'recipe.json').read_text())
            self.assertEqual(recipe['palette'],'soundings')
            self.assertGreater(recipe['perturbation_scale'],0)
            inks=EDITIONS['soundings'].colors
            with (dest/'tiles.csv').open() as fd:
                self.assertTrue(all(r['ground_hex'] in inks for r in csv.DictReader(fd)))
            self.assertIn('translate(1.0000 -1.0000)',(dest/'plate.svg').read_text())
            original=(dest/'plate.svg').read_bytes()
            self.assertEqual(self.cli('cleavage',dest).returncode,2)
            self.assertEqual((dest/'plate.svg').read_bytes(),original)

if __name__=='__main__':
    unittest.main()
