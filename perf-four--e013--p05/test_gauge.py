import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image
from examples.make_scan import specimen
from gauge import ScanError, measure
from calibration import reference_receipt, period_bounds


class TestCalibration(unittest.TestCase):
    def test_compound_and_missing_slots(self):
        report=measure(specimen(missing=True),300)
        self.assertAlmostEqual(report['axes']['horizontal']['gauge'],10.5,delta=.04)
        self.assertAlmostEqual(report['axes']['vertical']['gauge'],11,delta=.04)
        top=report['edges']['top']
        self.assertEqual(top['missing_internal_slots'],[4,9])
        self.assertEqual(len(top['tips']),len(top['used'])-3)
        for tip in top['tips']:
            a,b=tip['between_slots']
            ends=[row['xy'] for row in top['used'] if row['slot'] in (a,b)]
            self.assertLess(ends[0][0],tip['xy'][0])
            self.assertLess(tip['xy'][0],ends[1][0])
            self.assertLess(tip['xy'][1],min(x[1] for x in ends))

    def test_optical_dpi_scales_gauge(self):
        im=specimen()
        normal=measure(im,300)
        wrong=measure(im,450)
        for axis in normal['axes']:
            self.assertAlmostEqual(wrong['axes'][axis]['gauge'],1.5*normal['axes'][axis]['gauge'],delta=.025)

    def test_disagreeing_edges(self):
        axes=measure(specimen(opposite=12),300)['axes']
        self.assertEqual(axes['horizontal'],{'status':'opposing_edges_disagree'})
        self.assertEqual(axes['vertical']['status'],'opposing_edges_agree')

    def test_straight_edges(self):
        report=measure(specimen(horizontal=None,vertical=None),300)
        self.assertTrue(all(row['status']=='insufficient' for row in report['edges'].values()))

    def test_bad_resolution_and_empty_scan(self):
        for dpi in (0,9999,float('nan')):
            with self.assertRaises(ScanError):
                measure(specimen(),dpi)
        with self.assertRaises(ScanError):
            measure(Image.new('RGB',(400,360)),300)

    def test_rotated_on_plain_background(self):
        image=specimen().rotate(2,Image.Resampling.BICUBIC,fillcolor='#172526')
        gauge=measure(image,300)['axes']
        self.assertAlmostEqual(gauge['horizontal']['gauge'],10.5,delta=.09)
        self.assertAlmostEqual(gauge['vertical']['gauge'],11,delta=.09)

    def test_real_scan_through_cli(self):
        with tempfile.TemporaryDirectory(dir='.') as target:
            subprocess.run([sys.executable,'-B','gauge.py','examples/adams-600.jpg','--dpi','600','--out',target],
                           check=True,capture_output=True)
            report=json.loads((Path(target)/'report.json').read_text())
            self.assertEqual(report['axes']['horizontal']['status'],'insufficient')
            self.assertEqual(report['axes']['vertical']['status'],'opposing_edges_agree')
            self.assertEqual(report['calibration']['jfif_density_unit'],0)
            self.assertIsNone(report['calibration']['embedded_dpi'])
            self.assertEqual(report['calibration']['scale_verification'],'no physical reference measured')
            self.assertAlmostEqual(report['edges']['left']['pitch_px'],48.41,delta=.03)
            self.assertAlmostEqual(report['axes']['vertical']['gauge'],9.781,delta=.055)
            self.assertAlmostEqual(report['axes']['vertical']['gauge'],10,delta=.30)
            with Image.open(Path(target)/'proof.png') as im:
                im.verify()


class TestAxisScale(unittest.TestCase):
    def test_independent_marks_asymmetric_coupon(self):
        ref=json.loads(Path("examples/ruler-coupon.json").read_text())
        with Image.open("examples/ruler-coupon.png") as im:
            report=measure(im,reference=ref)
        self.assertEqual(report["calibration"]["kind"],"generated_marks")
        for axis,expected in (("horizontal",10.5),("vertical",11)):
            self.assertAlmostEqual(report["axes"][axis]["gauge"],expected,delta=.03)
        for edge in report["edges"].values():
            low,high=edge["gauge_range_scale_only"]
            self.assertLess(low,edge["gauge"])
            self.assertLess(edge["gauge"],high)

    def test_reference_validation(self):
        doc=json.loads(Path("examples/ruler-coupon.json").read_text())
        for key,value in (("end_px",[9999,66]),("end_px",[300,67]),
                          ("length_mm",0),("length_error_mm",21),("endpoint_error_px",200)):
            invalid=copy.deepcopy(doc)
            invalid["x"][key]=value
            with self.subTest(key=key,value=value),self.assertRaises(ValueError):
                reference_receipt(invalid,(546,292))
        with self.assertRaises(ValueError):
            reference_receipt(doc,(420,365))

    def test_analytic_scale_bounds(self):
        doc=json.loads(Path("examples/ruler-coupon.json").read_text())
        cal=reference_receipt(doc,(546,292))
        # 26 px horizontal, at a 13 px/mm scale, covers exactly 2 mm.
        low,high=period_bounds(26,0,cal)
        self.assertAlmostEqual(low,259/26)
        self.assertAlmostEqual(high,261/26)
        # Diagonal pitch uses both mm scales: (13 px,8 px) = (1 mm,1 mm).
        for a in ("x","y"):
            doc[a]["endpoint_error_px"]=0
        exact=period_bounds(13,8,reference_receipt(doc,(546,292)))
        self.assertAlmostEqual(exact[0],20/(2**.5))
        self.assertEqual(exact[0],exact[1])

    def test_real_stretch_corrects_single_dpi(self):
        with Image.open("examples/adams-600.jpg") as im:
            original=measure(im,600)
        ref=json.loads(Path("examples/adams-stretched.json").read_text())
        with Image.open("examples/adams-stretched.png") as im:
            wrong=measure(im,600)
            corrected=measure(im,reference=ref)
        self.assertGreater(wrong["axes"]["vertical"]["gauge"],13)
        self.assertAlmostEqual(corrected["axes"]["vertical"]["gauge"],original["axes"]["vertical"]["gauge"],delta=.06)
        self.assertEqual(corrected["axes"]["horizontal"]["status"],"insufficient")
        self.assertEqual(corrected["calibration"]["kind"],"inherited_scale")

    def test_wrong_reference_file_stops_before_output(self):
        with tempfile.TemporaryDirectory(dir='.') as tmp:
            out=Path(tmp)/"out"
            args=[sys.executable,"-B","gauge.py","examples/adams-600.jpg","--reference",
                  "examples/ruler-coupon.json","--out",str(out)]
            result=subprocess.run(args,capture_output=True,text=True)
            self.assertEqual(result.returncode,2)
            self.assertIn("sha256",result.stderr)
            self.assertFalse(out.exists())


if __name__=='__main__':
    unittest.main(verbosity=2)
