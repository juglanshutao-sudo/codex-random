import math
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET

from budget import inverse_budget
from reread import N, Plate

ROOT=Path(__file__).resolve().parents[1]
ORIGINAL=ROOT/'demo/ink/plate.svg'
FIXTURES=ROOT/'evidence/v4'


class PrintedLabelTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.file=Path(self.tmp.name)/'edit.svg'

    def test_paper_order_disagrees_with_source_order(self):
        with self.assertRaisesRegex(ValueError,'paper order'):
            Plate(FIXTURES/'swapped.svg')

    def test_reorder_without_metadata_and_synchronous_shift(self):
        old=Plate(ORIGINAL)
        new=Plate(FIXTURES/'shifted.svg')
        c=old.rulers['C']
        dy_dlog=(c.y(200)-c.y(2))/math.log(100)
        expected=20*math.exp(-.75/dy_dlog)
        self.assertAlmostEqual(new.read(4,5)['read'],expected,places=7)
        self.assertTrue(inverse_budget(new,15,32,1)['certified'])

    def test_monotone_edit_uses_printed_value(self):
        tree=ET.parse(ORIGINAL)
        g=tree.find(f".//{N}g[@id='ruler-C']")
        next(n for n in g.iter(N+'text') if n.text=='20').text='21'
        tree.write(self.file)
        p=Plate(self.file)
        self.assertAlmostEqual(p.read(4,5)['read'],21,places=7)

    def test_orphan_duplicate_and_indirect_offset(self):
        for mutation in ('far-x','between-majors','same-slot','unattached','dy','long-orphan'):
            with self.subTest(mutation=mutation):
                tree=ET.parse(ORIGINAL)
                group=tree.find(f".//{N}g[@id='ruler-C']")
                nums={n.text:n for n in group.iter(N+'text')}
                n=nums['20']
                if mutation=='far-x':
                    n.set('x',str(float(n.get('x'))+9))
                elif mutation=='between-majors':
                    n.set('y',str((float(n.get('y'))+float(nums['25'].get('y')))/2))
                elif mutation=='same-slot':
                    n.set('y',nums['25'].get('y'))
                elif mutation=='unattached':
                    ln=group.find(f"{N}line[@data-value='20.0']")
                    ln.set('x1',str(float(ln.get('x1'))+.5))
                elif mutation=='long-orphan':
                    group.remove(n)
                else:
                    group.set('dy','12')
                tree.write(self.file)
                with self.assertRaises(ValueError):
                    Plate(self.file)

    def test_x_reversal_of_svg_strokes_keeps_read(self):
        tree=ET.parse(ORIGINAL)
        for group in tree.findall(f"{N}g"):
            for ln in group.iter(N+'line'):
                for a,b in [('x1','x2'),('y1','y2')]:
                    v=ln.get(a)
                    ln.set(a,ln.get(b))
                    ln.set(b,v)
        tree.write(self.file)
        self.assertAlmostEqual(Plate(self.file).read(4,5)['read'],20,places=7)
