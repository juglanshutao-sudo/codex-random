import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from budget import floor_mm, inverse_budget
from press import compile_edition
from reread import Plate

ROOT=Path(__file__).resolve().parents[1]


class BudgetTests(unittest.TestCase):
    def check_bound(self,plate,bounds,target):
        report=inverse_budget(plate,*bounds,target)
        c=plate.rulers["C"]
        limit=report["allowed_middle_mm"]
        self.assertGreater(limit,0)
        for i in range(151):
            v=bounds[0]+(bounds[1]-bounds[0])*i/150
            y=c.y(v)
            for dy in (-limit,limit):
                read=c.value(y+dy)
                self.assertIsNotNone(read)
                self.assertLessEqual(abs(read-v),target+2e-7)
        return report

    def test_each_transform(self):
        for name,band,target in (("ink",(80,150),1),("trim",(13,22),.15),("focus",(10,30),.2)):
            with self.subTest(name=name):
                plate=Plate(ROOT/"demo"/name/"plate.svg")
                self.check_bound(plate,band,target)

    def test_negative_reciprocal_output(self):
        data=json.loads((ROOT/"examples/focus.json").read_text())
        for axis in data["axes"].values():
            lo,hi=axis["domain"]
            axis["domain"]=[-hi,-lo]
        data["checks"]=[[-30,-30]]
        with TemporaryDirectory() as tmp:
            p=Path(tmp)
            spec=p/"spec.json"
            spec.write_text(json.dumps(data))
            compile_edition(spec,p)
            self.check_bound(Plate(p/"plate.svg"),(-22,-10),.3)

    def test_tolerance_tradeoff_and_round_down(self):
        p=Plate(ROOT/"demo/ink/plate.svg")
        r=self.check_bound(p,(80,150),1)
        wa,wb=r["axis_weights"]
        self.assertFalse(r['certified'])
        self.assertIsNone(r['allowed_B_with_declared_A_mm'])
        self.assertAlmostEqual(wa*r['allowed_A_with_declared_B_mm']+wb*p.err[1],r['allowed_middle_mm'])
        self.assertLessEqual(float(floor_mm(r['allowed_middle_mm'])),r['allowed_middle_mm'])
        self.assertTrue(inverse_budget(p,10,40,1)['certified'])

    def test_nearest_page_end(self):
        p=Plate(ROOT/"demo/trim/plate.svg")
        r=inverse_budget(p,8,18,.15)
        self.assertEqual(r["limiting_factor"],"page edge")
        self.assertEqual(r["allowed_middle_mm"],0)
        near=inverse_budget(p,8.01,18,.15)
        self.assertGreater(near["allowed_middle_mm"],0)
        self.assertLess(near["allowed_middle_mm"],.06)

    def test_rescaled_or_restyled_paper_is_rejected(self):
        original=(ROOT/"demo/ink/plate.svg").read_text()
        for invalid in (original.replace('width="210mm"','width="420mm"',1),
                        original.replace('width="210mm"','width="210px"',1),
                        original.replace('<svg ', '<?xml-stylesheet href="paper.css"?>\n<svg ',1)):
            with TemporaryDirectory() as tmp:
                p=Path(tmp)/"plate.svg"
                p.write_text(invalid)
                with self.assertRaises(ValueError):
                    Plate(p)

    def test_unreachable_and_invalid(self):
        p=Plate(ROOT/"demo/focus/plate.svg")
        for args in ((4,20,.2),(5,20,.2),(10,39,.2),(30,15,1),(10,15,0),
                     (10,15,float("nan")),(10,math.inf,1)):
            with self.subTest(args=args),self.assertRaises(ValueError):
                inverse_budget(p,*args)
