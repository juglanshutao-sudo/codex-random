"""Run from the project directory: python -m unittest -v."""
import csv
import json
from math import radians
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from kam import read_ang, inspect, write_map
from rotations import GROUP, bunge, disorientation

FIXTURE = Path(__file__).parent / 'examples/check.ang'


class CubicTests(unittest.TestCase):
    def test_group_and_sign(self):
        self.assertEqual(len(set(GROUP)),24)
        for a in GROUP:
            for b in GROUP:
                self.assertLess(disorientation(a,b),1e-10)
        a = bunge(.34,.75,2.1)
        self.assertLess(disorientation(a,tuple(-v for v in a)),1e-10)

    def test_tiny_rotation(self):
        self.assertAlmostEqual(disorientation(bunge(0,0,0),bunge(0,radians(1e-7),0)),1e-7,places=11)

    def test_known_angles_threshold_and_reasons(self):
        scan = read_ang(FIXTURE)
        corner = inspect(scan,0,0,1)
        self.assertEqual(corner['valid_neighbors'],2)
        self.assertAlmostEqual(corner['kam_deg'],.5)
        self.assertEqual([e['reason'] for e in corner['edges']], ['outside','included','outside','included'])
        at_zero = inspect(scan,0,0,0)
        self.assertEqual(at_zero['valid_neighbors'],1)
        middle = inspect(scan,1,1,5)
        self.assertEqual([e['reason'] for e in middle['edges']],
                         ['above_threshold','neighbor_unindexed','above_threshold','different_phase'])
        self.assertIsNone(middle['kam_deg'])
        self.assertIsNone(inspect(scan,2,0,5)['kam_deg'])
        self.assertFalse(inspect(scan,2,2,5)['indexed'])
        self.assertIn('center_unindexed',[e['reason'] for e in inspect(scan,2,1,5)['edges']])

    def test_spatial_order_and_invalid_input(self):
        entries = FIXTURE.read_text().splitlines()
        header = [s for s in entries if s.startswith('#')]
        rows = [s for s in entries if not s.startswith('#')]
        with TemporaryDirectory() as td:
            source = Path(td)/'test.ang'
            source.write_text('\n'.join(header+rows[::-1]))
            self.assertEqual(read_ang(FIXTURE).points,read_ang(source).points)
            for text, reason in [(FIXTURE.read_text().replace('SqrGrid','HexGrid'),'SqrGrid'),
                                 (FIXTURE.read_text().replace('43','23',1),'symmetry'),
                                 ('\n'.join(header+rows[:-1]),'expected 9 pixels'),
                                 ('\n'.join(header+rows[:-1]+rows[:1]),'duplicate grid'),
                                 (FIXTURE.read_text().replace('10 22','10.2 22',1),'off-grid')]:
                with self.subTest(reason):
                    source.write_text(text)
                    with self.assertRaisesRegex(ValueError,reason):
                        read_ang(source)

    def test_map_integrity_and_scaling(self):
        scan = read_ang(FIXTURE)
        with TemporaryDirectory() as td:
            dest = Path(td)/'result'
            summary = write_map(scan,dest,1,[(0,0)])
            self.assertEqual(sum(summary['directed_edge_counts'].values()),36)
            with (dest/'points.csv').open() as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(rows[2]['kam_deg'],'')
            body = (dest/'kam.pgm').read_bytes().split(b'\n',3)[3]
            self.assertEqual(len(body),9)
            self.assertEqual(body[2],0)
            self.assertIn(body[0],(128,129))
            self.assertEqual(json.loads((dest/'audit.json').read_text())[0]['valid_neighbors'],2)
            with self.assertRaisesRegex(ValueError,'already exists'):
                write_map(scan,dest,2,[])

    def test_saved_independent_reference(self):
        scan = read_ang(Path(__file__).parent/'data/sdss.ang')
        with (Path(__file__).parent/'evidence/v0-orix.csv').open() as src:
            for row in csv.DictReader(src):
                def orientation(field):
                    index = int(row[field])
                    return scan.points[index % scan.width,index // scan.width].orientation
                angle = disorientation(orientation('index_a'),orientation('index_b'))
                self.assertAlmostEqual(angle,float(row['orix_deg']),places=7)


if __name__ == '__main__':
    unittest.main()
